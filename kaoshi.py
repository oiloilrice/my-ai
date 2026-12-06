import requests

# 1. 填空：把你的 API Key 填在引号里（注意保留引号）
key = "sk-c91ab2bdf0fe479ca1ef479377376f43" 

# 2. 填空：把 DeepSeek 的请求地址填上（去昨天的代码里找找，以 https:// 开头的）
url = "https://api.deepseek.com/chat/completions" 

headers = {
    # 3. 填空：这里需要把你的 key 拼接进去，格式是 "Bearer " + key
    "Authorization": "Bearer "+key, 
    "Content-Type": "application/json"
}

print("=== 终端版 AI 启动 ===")

# 这是一个死循环，让程序一直跟你聊天
while True:
    # 4. 填空：让你能在黑框框里打字（用 input）
    user_text = input("你：")
    
    if user_text == "退出":
        break

    data = {
        "model": "deepseek-chat",
        # 5. 填空：把用户说的话放进去。格式是 [{"role": "user", "content": 用户的变量}]
        "messages": [{"role": "user", "content": user_text}]
    }

    # 发送请求
    r = requests.post(url, headers=headers, json=data)
    
    # 提取回答
    ai_reply = r.json()["choices"][0]["message"]["content"]
    
    # 打印回答
    print("AI: " + ai_reply)