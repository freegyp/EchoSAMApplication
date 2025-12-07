# src/ai-brain/app.py
import json
import os
import requests
from engine import run_swarm_cycle

def lambda_handler(event, context):
    """
    SQS 触发的主函数
    """
    # 1. 从 SQS 获取消息
    for record in event['Records']:
        body = json.loads(record['body'])
        
        user_id = body.get('userId')
        message_id = body.get('messageId') # 前端刚发的那条
        encrypted_content = body.get('content')
        
        print(f"🚀 开始处理用户 {user_id} 的消息...")
        
        # 2. 获取历史记录 (调 Node 接口)
        # history = fetch_history(user_id)
        
        # 3. 解密 (假设您在这里做)
        # user_input = decrypt(encrypted_content)
        
        # 4. 🌟 召唤 AI 战队 🌟
        # 构造当前对话上下文
        # current_context = history + [{"role": "user", "content": user_input}]
        
        response_text = run_swarm_cycle(current_context, user_id)
        
        # 5. 加密并回传 (调 Node 接口)
        # encrypted_response = encrypt(response_text)
        # send_to_node_api(user_id, encrypted_response)
        
        print(f"✅ 处理完成。")

    return {"statusCode": 200}