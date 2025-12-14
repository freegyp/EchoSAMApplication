import boto3
import json
import os
from botocore.exceptions import ClientError

# 获取环境变量里的 API Gateway Endpoint
# 注意：Lambda 环境变量里存的通常是 https://...
ENDPOINT_URL = os.environ.get('WS_ENDPOINT_URL')

# 初始化 client (在 Handler 外面初始化，利用容器复用连接池)
# 这一步非常关键：Management API 必须走 HTTPS 协议
apigw_client = boto3.client('apigatewaymanagementapi', endpoint_url=ENDPOINT_URL)

def send_to_connection(connection_id, data):
    """
    给指定连接发消息
    :param connection_id: WebSocket 连接 ID
    :param data: 要发送的字典数据 (会自动转 JSON)
    :return: True (发送成功), False (发送失败或连接已断开)
    """
    if not ENDPOINT_URL:
        print("❌ Error: WS_ENDPOINT_URL is not set.")
        return False

    try:
        apigw_client.post_to_connection(
            ConnectionId=connection_id,
            Data=json.dumps(data).encode('utf-8')
        )
        return True
    
    except apigw_client.exceptions.GoneException:
        # 410 Gone: 说明用户已经断开连接，但数据库还没删
        print(f"👻 Connection {connection_id} is gone.")
        return False
        
    except ClientError as e:
        print(f"❌ Failed to send message to {connection_id}: {e}")
        return False