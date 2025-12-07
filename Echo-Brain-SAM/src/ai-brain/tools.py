# src/ai-brain/tools.py
import os
import json
import requests
from openai import OpenAI
from colorama import Fore, Style # 生产环境看 log 用
from src.shared.node_client import NodeClient

vision_client = OpenAI(api_key=os.environ.get('OPENAI_API_KEY'))

NODE_API_URL = os.environ.get('NODE_SERVICE_URL') # 从环境变量读

# --- 工具定义 Schema (和 Colab 一样) ---
# 1. 视觉审计
vision_tool_def = {
    "type": "function",
    "function": {
        "name": "visual_audit",
        "description": "Analyze a user-uploaded photo (physique, fashion, or environment) to generate a visual assessment vector.",
        "parameters": {
            "type": "object",
            "properties": {
                "image_url": {
                    "type": "string",
                    "description": "The URL of the image to analyze (e.g., from S3)."
                },
                "audit_focus": {
                    "type": "string",
                    "enum": ["physique", "fashion", "vibe"],
                    "description": "What to focus on."
                }
            },
            "required": ["image_url"]
        }
    }
}

# 2. 数据库查询
query_db_def = {
    "type": "function",
    "function": {
        "name": "query_db",
        "description": "Search for people. Can perform general matching OR visual verification.",
        "parameters": {
            "type": "object",
            "properties": {
                "query_text": {"type": "string", "description": "Keywords describing the target person."},
                "search_type": {"type": "string", "enum": ["general_match", "visual_verification", "chronos_match"]},
                "latitude": {"type": "number"},
                "longitude": {"type": "number"},
                "radius_km": {"type": "number"}
            },
            "required": ["query_text", "search_type"]
        }
    }
}

# 3. 更新画像
update_profile_def = {
    "type": "function",
    "function": {
        "name": "update_profile",
        "description": "Update user's profile/tags.",
        "parameters": {
            "type": "object",
            "properties": {
                "key": {"type": "string", "description": "Field to update (e.g. 'career_goal', 'political_view', 'aesthetic')."},
                "value": {"type": "string", "description": "The value."},
                "reason": {"type": "string", "description": "Reason."}
            },
            "required": ["key", "value", "reason"]
        }
    }
}

# --- 🔥 4. 新增：记录记忆 (补全这个！) ---
log_memory_def = {
    "type": "function",
    "function": {
        "name": "log_memory",
        "description": "Log a SPECIFIC life event, encounter, or action into the timeline (Chronos). DO NOT use for general traits.",
        "parameters": {
            "type": "object",
            "properties": {
                "content": {
                    "type": "string", 
                    "description": "The objective description of the event (e.g., 'Met roommate Tom', 'Baked brownies')."
                },
                "timestamp": {
                    "type": "string", 
                    "description": "When it happened (YYYY-MM-DD HH:MM). Infer from context if not explicit."
                },
                "location": {
                    "type": "string", 
                    "description": "Where it happened (e.g., 'W&M Dorm', 'Target')."
                },
                "tags": {
                    "type": "array", 
                    "items": {"type": "string"}, 
                    "description": "Keywords for indexing (e.g., 'Social', 'Cooking', 'Romance')."
                }
            },
            "required": ["content"]
        }
    }
}

# 5. 转接工具
transfer_tools_def = [
    {"type": "function", "function": {"name": "transfer_to_shadow", "description": "For emotions, psychology, reflection, memories, desires."}},
    {"type": "function", "function": {"name": "transfer_to_coach", "description": "For strategy, career, skills, learning, discipline, specific questions."}},
    {"type": "function", "function": {"name": "transfer_to_broker", "description": "For finding people, networking, dating, verifying identity."}},
    {"type": "function", "function": {"name": "transfer_to_scout", "description": "For auditing assets (images/docs) uploaded by user."}},
]
# ... 其他 def ...

# --- 工具逻辑实现 (改成调接口) ---

def visual_audit_logic(image_url, audit_focus="physique", **kwargs):
    """
    Agent 5 (Scout) 的真·视觉审计逻辑
    调用 GPT-4o / Gemini Vision 进行图片分析
    """
    user_id = kwargs.get('user_id', 'Unknown')
    print(f"👁️ [Scout Vision] 正在审计图片: {audit_focus} | User: {user_id}")

    # 1. 定义 Scout 的毒舌 Prompt
    system_prompt = """
    You are Agent Scout, an objective, highly analytical visual auditor for the 'Echo' system.
    Your job is to analyze user photos to extract data for matching.
    
    **TONE:** Clinical, precise, slightly judgmental but fair. No sugar-coating.
    
    **OUTPUT FORMAT:** JSON only. Keys:
    - `summary`: A 1-sentence visual description (for vector embedding).
    - `tags`: List of 3-5 visual tags (e.g., "Broad Shoulders", "Preppy", "Messy Room").
    - `score`: 1-10 rating based on the audit focus.
    - `verdict`: A sharp comment on what needs improvement.
    """

    # 2. 构造视觉请求
    try:
        response = vision_client.chat.completions.create(
            model="gpt-4o", # 必须用支持视觉的模型
            messages=[
                {
                    "role": "system", 
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": f"Audit this photo. Focus on: {audit_focus}."},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": image_url,
                                "detail": "high" # 高清模式细节更准
                            }
                        },
                    ],
                }
            ],
            response_format={"type": "json_object"}, # 强制输出 JSON
            max_tokens=500
        )
        
        result_json = response.choices[0].message.content
        result_data = json.loads(result_json)

        # --- 🔥 3. 自动资产化 (Auto-Weaponization) ---
        # Scout 看完后，自动把结果写进用户的 visual_vector
        # 这里调用 NodeClient 更新画像 (假设您已经有了 update_user_attribute)
        
        # 我们可以把 Scout 的评价拼成一段话，作为 visual_description
        visual_desc = f"Scout Audit ({audit_focus}): {result_data['summary']} Tags: {', '.join(result_data['tags'])}"
        
        # 异步调用更新 (在真实代码中可能需要 import NodeClient)
        # NodeClient.update_user_attribute(user_id, "appearance", visual_desc, "Scout Visual Audit")

        return json.dumps(result_data)

    except Exception as e:
        print(f"❌ [Vision Error] {e}")
        return json.dumps({"error": "Failed to analyze image", "details": str(e)})

def query_db_logic(query_text, search_type="general_match", latitude=None, longitude=None, radius_km=10, **kwargs):
    """
    Agent 3 & 4 (Broker) 的查询逻辑 - 全功能融合版
    支持：通用匹配、视觉验证、时空记忆回溯
    """
    print(f"{Fore.BLUE}💾 [DB Tool] 模式: {search_type} | 查询: '{query_text}'...{Style.RESET_ALL}")

    user_id = kwargs.get('user_id')

    # 如果 AI 提供了坐标，打印一下以供确认
    if latitude and longitude:
        print(f"   📍 [Geo Filter] 中心: ({latitude}, {longitude}) | 半径: {radius_km}km")

    # 1. 调用 Node 接口
    # (注意：NodeClient.search_vectors 需要您同事实现下面的一条龙逻辑)
    try:
        response = NodeClient.search_vectors(
            query=query_text,
            search_type=search_type,
            lat=latitude,
            lon=longitude,
            radius=radius_km,
            user_id=user_id
        )
        
        # 2. 直接返回结果 (Node 已经把 User 详情拼进去了)
        if response.status_code == 200:
            # Node 返回的 JSON 结构应该直接是 Agent 能读懂的格式
            # e.g., { "match_found": true, "type": "Chronos_Match", "candidate_code": "User_Liz", ... }
            return json.dumps(response.json()) 
        else:
            return json.dumps({"match_found": False, "message": "Search failed."})
            
    except Exception as e:
        return json.dumps({"match_found": False, "message": str(e)})

    return json.dumps({"match_found": False, "message": "No high-confidence match found."})
    # # =====================================================
    # # 分支 1: 时空记忆匹配 (The "Missed Connection")
    # # =====================================================
    # if search_type == "chronos_match":
    #     print(f"   🕵️ [Detective] 正在检索 'Memories' 集合 (寻找时空重叠)...")

    #     # 1. 搜 Memories 集合
    #     match, score = db.search(
    #         query_text,
    #         collection_name="memories", # <--- 查事
    #         threshold=0.2, # 记忆匹配稍微宽松点
    #         center_lat=latitude,
    #         center_lon=longitude,
    #         radius_km=radius_km
    #     )

    #     if match:
    #         # 2. 如果找到了记忆，反查那个“当事人”是谁
    #         target_user_id = match['payload'].get('user_id')
    #         target_user = db.get_user(target_user_id)

    #         if target_user:
    #             # 返回记忆细节 + 人的基本信息
    #             return json.dumps({
    #                 "match_found": True,
    #                 "type": "Chronos_Match (Event)",
    #                 "event_context": match['payload'].get('visual_tags', []),
    #                 "candidate_code": f"User_{target_user.get('name')}", # 真实场景需脱敏
    #                 "memory_timestamp": match['payload'].get('timestamp'),
    #                 "system_instruction": "TIMELINE MATCH CONFIRMED. The user was indeed there. Report the connection."
    #             })

    #     return json.dumps({"match_found": False, "message": "No matching past event found in memory timeline."})

    # # =====================================================
    # # 分支 2: 视觉验证 (Visual Verification)
    # # =====================================================
    # elif search_type == "visual_verification":
    #      # 视觉验证可以用低阈值 (0.2)，且主要搜 'users'
    #      match, score = db.search(
    #         query_text,
    #         collection_name="users",
    #         threshold=0.2,
    #         center_lat=latitude,
    #         center_lon=longitude,
    #         radius_km=radius_km
    #      )

    #      if match:
    #          return json.dumps({
    #              "match_found": True,
    #              "type": "Visual_Verification_Success",
    #              "candidate": match['name'],
    #              "confidence": f"High (Vector Score: {score:.2f})",
    #              "profile_snippet": f"{match.get('desc')} | Vibe: {match.get('vibe')}",
    #              "system_instruction": "VISUAL MATCH CONFIRMED. Describe the match but DO NOT reveal PII."
    #          })
    #      else:
    #          return json.dumps({"match_found": False, "message": "No one found matching that visual description at that location."})

    # # =====================================================
    # # 分支 3: 通用匹配 (General Match - Dating/Career)
    # # =====================================================
    # else:
    #     # 默认搜 Users 集合
    #     match, score = db.search(
    #         query_text,
    #         collection_name="users", # <--- 查人
    #         threshold=0.25,
    #         center_lat=latitude,
    #         center_lon=longitude,
    #         radius_km=radius_km
    #     )

    #     if match:
    #         # 排除自己
    #         if match.get('_id') == "u_Yupeng":
    #             return json.dumps({"match_found": False, "message": "Found yourself. Searching for others..."})

    #         # 返回所有非私密字段 (Safe Profile)
    #         safe_profile = {k: v for k, v in match.items() if not k.startswith('_')}

    #         return json.dumps({
    #             "match_found": True,
    #             "user_data": safe_profile,
    #             "score": f"{score:.2f}",
    #             # 强力指令，防止死循环
    #             "system_instruction": "MATCH FOUND SUCCESSFULLY. DO NOT CALL QUERY_DB AGAIN. IMMEDIATE ACTION REQUIRED: ANSWER THE USER BASED ON THIS DATA."
    #         })

    # return json.dumps({"match_found": False, "message": "No high-confidence match found."})


def update_profile_logic(key, value, reason, **kwargs):
    """
    SAM 版：调用 NodeClient 更新用户画像
    """
    # 1. 获取 user_id (由 engine.py 注入)
    user_id = kwargs.get('user_id')
    if not user_id:
        return json.dumps({"status": "error", "message": "Missing user_id context"})

    print(f"📝 [API Update] User: {user_id} | Key: {key} | Value: {value} | Reason: {reason}")

    try:
        # 2. 调用 Node 接口
        response = NodeClient.update_user_attribute(user_id, key, value, reason)

        # 3. 处理响应
        if response.status_code in [200, 201]:
            return json.dumps({
                "status": "success", 
                "updated": key, 
                "target_user": user_id,
                "message": "Profile updated via API"
            })
        else:
            return json.dumps({
                "status": "error", 
                "message": f"API Error {response.status_code}: {response.text}"
            })

    except Exception as e:
        return json.dumps({
            "status": "error", 
            "message": f"Connection failed: {str(e)}"
        })

# --- 🔥 新增：记忆记录逻辑 ---
def log_memory_logic(content, timestamp=None, location=None, tags=None, **kwargs):
    """
    Agent 1 (Shadow) 的事件记录逻辑 (SAM 版)
    调用后端接口存储记忆。
    """
    # 1. 获取 user_id (由 engine.py 注入)
    target_user_id = kwargs.get('user_id')
    
    print(f"{Fore.MAGENTA}🧠 [API Call] 记录时空记忆...{Style.RESET_ALL}")
    print(f"   📜 内容: {content}")

    if not target_user_id:
        return json.dumps({"error": "Missing user context"})

    try:
        # 2. 调用 NodeClient
        response = NodeClient.create_memory(
            user_id=target_user_id,
            content=content,
            timestamp=timestamp,
            location=location,
            tags=tags
        )
        
        # 3. 处理响应
        if response.status_code in [200, 201]:
            # Node 端可能会返回生成的 memory_id
            memory_id = response.json().get('_id', 'unknown')
            return json.dumps({
                "status": "success", 
                "message": f"Memory logged in timeline (ID: {memory_id})."
            })
        else:
            return json.dumps({
                "status": "error", 
                "message": f"API Error {response.status_code}: {response.text}"
            })
            
    except Exception as e:
        return json.dumps({
            "status": "error", 
            "message": f"Memory logging failed: {str(e)}"
        })

# --- 导出工具映射 ---
TOOLS_MAP = {
    "visual_audit": visual_audit_logic,
    "query_db": query_db_logic,
    "update_profile": update_profile_logic,
    "log_memory": log_memory_logic
}