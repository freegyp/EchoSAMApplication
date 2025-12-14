import json
import os
import boto3
from src.shared.utils import send_ws_signal

sqs = boto3.client('sqs')
NODE_API = os.environ['NODE_SERVICE_URL']

def handle_request(event, context):
    """路由分发：只处理聊天相关"""
    path = event['rawPath'] # HttpApi 使用 rawPath
    method = event['requestContext']['http']['method']
    
    if path == '/chat/send' and method == 'POST':
        return send_message(event)
    elif path == '/chat/history' and method == 'GET':
        return get_history(event)
    # ... 其他路由
    
    return {"statusCode": 404, "body": "Chat route not found"}

def send_message(event):
    # ... (之前的发消息逻辑) ...
    pass

def get_history(event):
    # ... (之前的拉取历史逻辑) ...
    pass