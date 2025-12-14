import json
from src.shared.node_client import NodeClient

def handle_request(event, context):
    """
    处理 /user 相关的 REST 请求
    """
    path = event['rawPath']
    method = event['requestContext']['http']['method']
    
    # 假设 User ID 已经由 Cognito Authorizer 解析并放在这里
    # user_id = event['requestContext']['authorizer']['jwt']['claims']['sub']
    user_id = event['requestContext']['authorizer']['iam']['cognitoIdentity']['identityId']

    # 1. 获取个人资料 (GET /user/profile)
    if path == '/user/profile' and method == 'GET':
        res = NodeClient.get_user_profile(user_id)
        return {
            "statusCode": res.status_code,
            "body": json.dumps(res.json())
        }

    # 2. 更新资料 (POST /user/profile)
    # 比如用户改了个签名，或者改了身高
    elif path == '/user/profile' and method == 'POST':
        body = json.loads(event['body'])
        res = NodeClient.update_user_profile(user_id, body)
        return {
            "statusCode": res.status_code,
            "body": json.dumps(res.json())
        }

    # 3. 注册/初始化 (POST /user/init)
    # 通常在 App 第一次登录后调用
    elif path == '/user/init' and method == 'POST':
        body = json.loads(event['body'])
        email = event['requestContext']['authorizer']['jwt']['claims']['email']
        res = NodeClient.register_user(user_id, email, body)
        return {
            "statusCode": res.status_code,
            "body": json.dumps(res.json())
        }

    return {"statusCode": 404, "body": "Not Found"}