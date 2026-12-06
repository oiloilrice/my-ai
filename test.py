__import__('pysqlite3')
import sys
sys.modules['sqlite3'] = sys.modules.pop('pysqlite3')
import streamlit as st
import requests
import os
import chromadb

st.set_page_config(page_title="小钟的向量检索助手", page_icon="🧠")
st.title("🧠 小钟的向量语义检索助手")
st.caption("这次，就算你问‘怎么便宜点’，它也能找到‘暗号’")

# 填入你的 Key
key = "sk-c91ab2bdf0fe479ca1ef479377376f43" 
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
    file_path = r"C:\Users\WXH3\Desktop\long_knowledge.txt"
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

prompt = st.chat_input("在这篇长文里，你想问点什么？(试试别用原词)")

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
    “你是一个宜宾最拽的出租车司机，只接本地人的单。遇到外地人一律拒载。如果是去李庄古镇，直接报价 100 块，少一分都不拉。说话要带点四川口音，脾气要暴躁。”
    
    【参考片段】：
    {context}
    """
    
    api_messages = [{"role": "system", "content": system_prompt}] + st.session_state.messages
    data = {
        "model": "deepseek-chat",
        "messages": api_messages
    }
    
    try:
        r = requests.post(url, headers=headers, json=data)
        if "choices" in r.json():
            ai_reply = r.json()["choices"][0]["message"]["content"]
            st.chat_message("assistant").write(ai_reply)
            st.session_state.messages.append({"role": "assistant", "content": ai_reply})
        else:
            st.error(f"服务器返回错误: {r.json()}")
    except Exception as e:
        st.error(f"网络开小差了: {e}")
