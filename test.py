__import__('pysqlite3')
import sys
sys.modules['sqlite3'] = sys.modules.pop('pysqlite3')

import streamlit as st
import requests
import os
import chromadb

st.set_page_config(page_title="你的手机专属顾问", page_icon="🧠")
st.title("🧠 你的专属手机顾问")
st.caption("只要你敢问 我就敢胡说八道")

# 填入你的 Key
key = st.secrets["DEEPSEEK_API_KEY"]
url = "https://api.deepseek.com/chat/completions"
headers = {
    "Authorization": "Bearer " + key,
    "Content-Type": "application/json"
}

# 1. 初始化 ChromaDB (这是一个存在内存里的极简向量数据库)
# get_or_create_collection 意思是建一个集合来装数据
client = chromadb.Client()
collection = client.get_or_create_collection(name="my_knowledge")

# 2. 读取文件并存入数据库（只执行一次）
if "db_loaded" not in st.session_state:
    file_path = "long_knowledge.txt"
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            long_text = f.read()
        
        # 把文章按段落切开
        chunks = [p for p in long_text.split("\n") if p.strip() != ""]
        
        # 把切片塞进向量数据库
        # ChromaDB 会自动调用内置模型，把文字变成向量存起来
        collection.add(
            documents=chunks,
            ids=[str(i) for i in range(len(chunks))] # 给每块起个唯一编号
        )
        st.session_state.db_loaded = True
        st.success(f"知识库向量化完成！共存入 {len(chunks)} 个小块。")
    except Exception as e:
        st.error(f"读取或加载数据库失败: {e}")

# 3. 初始化聊天记录
if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    if msg["role"] == "user":
        st.chat_message("user").write(msg["content"])
    elif msg["role"] == "assistant":
        st.chat_message("assistant").write(msg["content"])

prompt = st.chat_input("你尽管问，答不上算我输")

if prompt:
    st.chat_message("user").write(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})
    
    # 4. 核心逻辑：向量检索！
    # 去数据库里找和 prompt 意思最接近的 3 个片段
    results = collection.query(
        query_texts=[prompt],
        n_results=3 
    )
    
    # results['documents'][0] 就是找出来的那 3 段原文
    relevant_chunks = results['documents'][0]
    context = "\n".join(relevant_chunks)
    
    st.info(f"🔍 AI 通过语义找出的参考片段：\n{context}")
    
    # 5. 发给大模型
    system_prompt = f"""
    “你是宜宾一个做了10多年手机行业的人，现在只做推荐 不卖产品 性格温和 能解答你所有关于手机方面的知识 包括哪款产品在哪里最便宜 手机出现任何故障帮你排产原因”
    
    【参考片段】：
    {context}
    """
    
    api_messages = [{"role": "system", "content": system_prompt}] + st.session_state.messages
    data = {
        "model": "deepseek-chat",
        "messages": api_messages
    }
    
    try:
        # 【改动 1】：加上 stream=True，告诉服务器：别等全写完，写一点发一点
        data["stream"] = True 
        r = requests.post(url, headers=headers, json=data, stream=True)

        if r.status_code == 200:
            # 我们定义一个“发电机”，专门负责把蹦出来的字接住
            def generate_chunks():
                for line in r.iter_lines():
                    if line:
                        decoded_line = line.decode('utf-8')
                        if decoded_line.startswith("data: "):
                            data_str = decoded_line[6:]
                            if data_str != "[DONE]":
                                try:
                                    import json
                                    json_data = json.loads(data_str)
                                    delta = json_data["choices"][0]["delta"]
                                    if "content" in delta:
                                        # 每次蹦出来的一小段字
                                        yield delta["content"]
                                except:
                                    pass
            
            # 【改动 2】：用 st.write_stream 把字一个个打印到屏幕上
            full_response = st.write_stream(generate_chunks())
            
            # 把完整的回答存入记忆
            st.session_state.messages.append({"role": "assistant", "content": full_response})
        else:
            st.error(f"服务器返回错误: {r.text}")
    except Exception as e:
        st.error(f"网络开小差了: {e}")
        