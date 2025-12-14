import json
import boto3
import os

# 初始化 Cognito 客户端
client = boto3.client('cognito-idp')

def lambda_handler(event, context):
    """
    Cognito PreSignUp Trigger
    用于将外部社交账号（Google/Apple）自动关联到已存在的邮箱账号
    """
    
    # 1. 检查触发源是否为外部提供商 (Google, Apple, Facebook 等)
    if event['triggerSource'] == 'PreSignUp_ExternalProvider':
        
        # 获取用户邮箱
        email = event['request']['userAttributes'].get('email')
        if not email:
            print("No email found in user attributes, skipping link.")
            return event

        user_pool_id = event['userPoolId']
        
        # 2. 在 User Pool 里查找是否已经有这个邮箱的用户了
        try:
            response = client.list_users(
                UserPoolId=user_pool_id,
                Filter=f'email = "{email}"'
            )
        except Exception as e:
            print(f"Error listing users: {str(e)}")
            # 出错了不要阻断用户注册，直接返回 event 让流程继续（或者抛出错误）
            return event

        users = response.get('Users', [])

        # 3. 如果找到了老用户，开始关联 (Link)
        if len(users) > 0:
            existing_user = users[0]
            existing_username = existing_user['Username']
            
            print(f"Found existing user: {existing_username} for email: {email}")
            print(f"Incoming external user: {event['userName']}")

            # 解析 incoming username，格式通常是 "Google_12345" 或 "Facebook_12345"
            # split('_', 1) 意思是从左边切一刀
            try:
                provider_name, provider_user_id = event['userName'].split('_', 1)
            except ValueError:
                # 如果格式不对（没有下划线），可能不是标准的 Social User，跳过
                return event

            # 4. 处理 Provider Name 的大小写 (特别是 Apple)
            # Node代码逻辑：providerName === "signinwithapple" ? "SignInWithApple" : Capitalized
            if provider_name.lower() == 'signinwithapple':
                destination_provider = 'SignInWithApple'
            else:
                # 首字母大写 (Google, Facebook)
                destination_provider = provider_name.capitalize()

            print(f"Linking {destination_provider} user {provider_user_id} to native user {existing_username}")

            # 5. 执行关联操作 (AdminLinkProviderForUser)
            try:
                client.admin_link_provider_for_user(
                    UserPoolId=user_pool_id,
                    DestinationUser={
                        'ProviderName': 'Cognito',
                        'ProviderAttributeValue': existing_username
                    },
                    SourceUser={
                        'ProviderName': destination_provider,
                        'ProviderAttributeName': 'Cognito_Subject',
                        'ProviderAttributeValue': provider_user_id
                    }
                )
                print("User linked successfully!")
                
                # 关联成功后，通常这就变成了登录操作，而不是注册操作
                # 某些情况下，你可能需要自动确认用户，但在 PreSignUp 里只要返回 event 即可
                
            except Exception as e:
                print(f"Failed to link user: {str(e)}")
                # 这里可以选择抛出异常阻止注册，或者仅仅 log 出来
                # raise e 

    # 必须把 event 原样返回，否则 Cognito 会报错
    return event