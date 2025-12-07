import json
import os
import requests
from src.shared.utils import send_ws_signal

NODE_API = os.environ['NODE_SERVICE_URL']

def handle_request(event, context):
    """路由分发：只处理联系人相关"""
    path = event['rawPath']
    method = event['requestContext']['http']['method']
    user_id = event['requestContext']['authorizer']['jwt']['claims']['sub'] # 假设用 JWT 鉴权

    if path == '/contacts/propose' and method == 'POST':
        return propose_connection(user_id, json.loads(event['body']))
    elif path == '/contacts/accept' and method == 'POST':
        return accept_connection(user_id, json.loads(event['body']))
    elif path == '/contacts' and method == 'GET':
        return list_contacts(user_id)
        
    return {"statusCode": 404, "body": "Contact route not found"}

def propose_connection(user_id, body):
    # 1. 调 Node 接口存 pending 状态
    # 2. 发 WS 信号给对方
    pass

def list_contacts(user_id):
    # 1. 调 Node 接口 GET /internal/connections
    # 2. 返回加密数据
    pass