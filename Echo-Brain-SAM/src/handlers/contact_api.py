import json
import os
import requests
from src.shared.utils import send_ws_signal

NODE_API = os.environ['NODE_SERVICE_URL']

def handle_request(event, context):
    """路由分发：只处理联系人相关"""
    route_key = event.get('routeKey')
    method = event['requestContext']['http']['method']

    claims = event['requestContext']['authorizer']['jwt']['claims']
    user_id = claims['sub']

    if route_key == 'POST /contacts/propose':#path == '/contacts/propose' and method == 'POST':
        return propose_connection(user_id, json.loads(event['body']))
    elif route_key == 'POST /contacts/accept':#path == '/contacts/accept' and method == 'POST':
        return accept_connection(user_id, json.loads(event['body']))
    elif route_key == 'GET /contacts':#path == '/contacts' and method == 'GET':
        return list_contacts(user_id)
        
    return {"statusCode": 404, "body": "Contact route not found"}

def propose_connection(user_id, body):
    # 1. 调 Node 接口存 pending 状态
    # 2. 发 WS 信号给对方
    pass

def accept_connection(user_id, body):
    pass

def list_contacts(user_id):
    # 1. 调 Node 接口 GET /internal/connections
    # 2. 返回加密数据
    pass