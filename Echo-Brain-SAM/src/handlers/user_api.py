import json
from shared.node_client import NodeClient

def handle_request(event, context):
    """
    处理 /user 相关的 REST 请求
    """
    route_key = event.get('routeKey')
    method = event['requestContext']['http']['method']
    
    # -------------------------------------------------------
    # 🔥 核心修改：从 JWT Claims 提取 User ID
    # -------------------------------------------------------
    # 之前是: authorizer -> iam -> cognitoIdentity -> identityId
    # 现在是: authorizer -> jwt -> claims -> sub
    # 'sub' (Subject) 是 User Pool 里分配给用户的唯一 UUID
    # -------------------------------------------------------
    claims = event['requestContext']['authorizer']['jwt']['claims']
    user_id = claims['sub']

    # 1. 获取个人资料 (GET /user/profile)
    if route_key == 'GET /user/profile':
        res = NodeClient.get_user_profile(user_id)
        return {
            "statusCode": res.status_code,
            "body": json.dumps(res.json())
        }

    # 2. 更新资料 (POST /user/profile)
    # 比如用户改了个签名，或者改了身高
    elif route_key == 'POST /user/profile':
        body = json.loads(event['body'])
        res = NodeClient.update_user_profile(user_id, body)
        return {
            "statusCode": res.status_code,
            "body": json.dumps(res.json())
        }

    # 3. 注册/初始化 (POST /user/init)
    # 通常在 App 第一次登录后调用
    elif route_key == 'POST /user/init':
        body = json.loads(event['body'])
        
        # 获取 email，为了安全起见给个默认值防止报错
        email = claims.get('email', '')

        res = NodeClient.register_user(user_id, email, body)
        return {
            "statusCode": res.status_code,
            "body": json.dumps(res.json())
        }

    return {"statusCode": 404, "body": "Not Found"}