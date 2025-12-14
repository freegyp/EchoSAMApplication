import json
import os
import boto3
import time
from botocore.exceptions import ClientError
from jose import jwt, jwk
from jose.utils import base64url_decode
import requests

dynamodb = boto3.resource('dynamodb')
TABLE_NAME = os.environ.get('TABLE_NAME')

REGION = os.environ.get('REGION')
USER_POOL_ID = os.environ.get('USER_POOL_ID')
APP_CLIENT_ID = os.environ.get('APP_CLIENT_ID')

keys = None

def get_keys():
    global keys
    if keys: return keys
    
    print("Fetching JWKS...") # 👈 加个日志看看是不是死在这里
    try:
        keys_url = f'https://cognito-idp.{REGION}.amazonaws.com/{USER_POOL_ID}/.well-known/jwks.json'
        # 记得设置 timeout，防止卡死
        response = requests.get(keys_url, timeout=5) 
        keys = response.json()['keys']
        return keys
    except Exception as e:
        print(f"❌ Failed to fetch JWKS: {e}")
        return None

# keys_url = f'https://cognito-idp.{REGION}.amazonaws.com/{USER_POOL_ID}/.well-known/jwks.json'
# with requests.get(keys_url) as response:
#     keys = response.json()['keys']

def connect_handler(event, context):
    """
    处理 WebSocket $connect 事件
    """
    print(f"Received event: {json.dumps(event)}")

    current_keys = get_keys()
    if not current_keys:
        return {'statusCode': 500, 'body': 'Server Config Error'}
    
    connection_id = event['requestContext']['connectionId']

    qs = event.get('queryStringParameters', {})
    if not qs: qs = {} # 防御性编程
    token = qs.get('token')
    
    user_id = "unknown"
    
    if not token:
        print("⛔️ No token provided.")
        return {'statusCode': 403, 'body': 'Forbidden: Missing Token'}
    
    try:
        # 验证并解码 JWT
        # 简单做法：这里我们先获取 header 找到对应的 key
        headers = jwt.get_unverified_headers(token)
        kid = headers['kid']
        # 找匹配的公钥
        key_index = -1
        for i in range(len(keys)):
            if kid == keys[i]['kid']:
                key_index = i
                break
        if key_index == -1:
            print('Public key not found in JWK set')
            return {'statusCode': 403, 'body': 'Forbidden: Invalid Key'}

        # 构建公钥
        public_key = jwk.construct(keys[key_index])
        
        # 验证签名、过期时间、Audience
        claims = jwt.decode(
            token,
            public_key,
            algorithms=['RS256'],
            audience=APP_CLIENT_ID,
            issuer=f'https://cognito-idp.{REGION}.amazonaws.com/{USER_POOL_ID}',
            options={'verify_at_hash': False}
        )
        
        # 鉴权成功！拿到 sub
        user_id = claims['sub']
        print(f"✅ Auth Success: {user_id}")

    except Exception as e:
        print(f"❌ Auth Failed: {e}")
        return {'statusCode': 403, 'body': 'Forbidden: Invalid Token'}
    
    print(f"Connecting: {connection_id}, User: {user_id}")

    if TABLE_NAME:
        table = dynamodb.Table(TABLE_NAME)
        try:
            ttl = int(time.time()) + 2 * 60 * 60 
            
            table.put_item(Item={
                'connectionId': connection_id,
                'userId': user_id,
                'connectedAt': int(time.time()),
                'ttl': ttl,
            })
            print("Connection saved to DynamoDB.")
        except ClientError as e:
            print(f"Failed to save connection: {e}")
            return {
                'statusCode': 500,
                'body': 'Failed to connect.'
            }
    else:
        print("WARNING: TABLE_NAME environment variable not set.")

    return {
        'statusCode': 200,
        'body': 'Connected.'
    }



def disconnect_handler(event, context):
    connection_id = event['requestContext']['connectionId']
    
    print(f"🔌 Disconnecting: {connection_id}")
    
    table = dynamodb.Table(TABLE_NAME)
    
    # 物理删除，保持数据库干净
    try:
        table.delete_item(Key={'connectionId': connection_id})
        print("✅ Connection removed from DB")
    except Exception as e:
        print(f"❌ Failed to delete connection: {e}")

    return {'statusCode': 200, 'body': 'Disconnected'}