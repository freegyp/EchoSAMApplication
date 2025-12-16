import os
import json
import time
import requests
# from colorama import Fore, Style

NODE_API_URL = os.environ.get('NODE_SERVICE_URL')
IS_MOCK_MODE = not NODE_API_URL

class MockResponse:
    """模拟 requests.Response 对象，防止报错"""
    def __init__(self, json_data, status_code=200):
        self._json = json_data
        self.status_code = status_code
        self.text = json.dumps(json_data)

    def json(self):
        return self._json

class NodeClient:

    @staticmethod
    def _log_mock(action, payload):
        print(f"⚠️ [Mock Mode] {action} (Not sent to Node.js)")
        print(f"   Payload: {json.dumps(payload, indent=2, ensure_ascii=False)}")


    @staticmethod
    def register_user(user_id, email, initial_profile):
        """基础业务：注册/创建用户"""
        if IS_MOCK_MODE:
            return MockResponse({
                "_id": user_id,
                "profile": {
                    "basic_info": {
                        "name": "Yupeng",
                        "gender": "Male",
                        "preference": "Female",
                        "birthday": "1991-08-18",
                        "bio": "Founder of Echo."
                    },
                    "derived_info": {
                        "zodiac": "Leo",
                        "age": 34, # 假设是未来
                        "location_label": "Williamsburg, VA"
                    },
                    "ai_model": {
                        "vibe_tags": ["Contrarian", "Founder", "High-Agency"],
                        "visual_tags": ["Stocky", "Broad Shoulders", "Glasses"],
                        "skills": ["Python", "Architecture", "Drinking Vodka"]
                    }
                },
                "attributes": {
                    "status": "active",
                    "is_founder": True, # 开启上帝模式
                    "custom_title": "Boss"
                }
            })
        
        payload = {
            "userId": user_id,
            "email": email,
            "profile": initial_profile
        }
        return requests.post(f"{NODE_API_URL}/internal/users", json=payload)

    @staticmethod
    def get_user_profile(user_id):
        """获取用户完整画像"""
        if IS_MOCK_MODE:
            # --- 📝 定义给同事看的数据契约 ---
            return MockResponse({
                "_id": user_id,
                "profile": {
                    "basic_info": {
                        "name": "Yupeng",
                        "gender": "Male",
                        "preference": "Female",
                        "birthday": "1991-08-18",
                        "bio": "Founder of Echo."
                    },
                    "derived_info": {
                        "zodiac": "Leo",
                        "age": 34, # 假设是未来
                        "location_label": "Williamsburg, VA"
                    },
                    "ai_model": {
                        "vibe_tags": ["Contrarian", "Founder", "High-Agency"],
                        "visual_tags": ["Stocky", "Broad Shoulders", "Glasses"],
                        "skills": ["Python", "Architecture", "Drinking Vodka"]
                    }
                },
                "attributes": {
                    "status": "active",
                    "is_founder": True, # 开启上帝模式
                    "custom_title": "Boss"
                }
            })
        
        return requests.get(f"{NODE_API_URL}/internal/users/{user_id}")

    @staticmethod
    def update_user_profile(user_id, updates):
        """基础业务：修改信息"""
        if IS_MOCK_MODE:
            return MockResponse({
                "_id": user_id,
                "profile": {
                    "basic_info": {
                        "name": "Yupeng",
                        "gender": "Male",
                        "preference": "Female",
                        "birthday": "1991-08-18",
                        "bio": "Founder of Echo."
                    },
                    "derived_info": {
                        "zodiac": "Leo",
                        "age": 34, # 假设是未来
                        "location_label": "Williamsburg, VA"
                    },
                    "ai_model": {
                        "vibe_tags": ["Contrarian", "Founder", "High-Agency"],
                        "visual_tags": ["Stocky", "Broad Shoulders", "Glasses"],
                        "skills": ["Python", "Architecture", "Drinking Vodka"]
                    }
                },
                "attributes": {
                    "status": "active",
                    "is_founder": True, # 开启上帝模式
                    "custom_title": "Boss"
                }
            })

        return requests.patch(f"{NODE_API_URL}/internal/users/{user_id}", json=updates)

    @staticmethod
    def update_user_attribute(user_id, key, value, reason):
        """Agent 更新用户画像"""
        if IS_MOCK_MODE:
            NodeClient._log_mock("Update Attribute", {"key": key, "value": value, "reason": reason})
            return MockResponse({"status": "success", "updated": key})
            
        payload = { "key": key, "value": value, "reason": reason, "source": "agent" }
        return requests.post(f"{NODE_API_URL}/internal/users/{user_id}/attributes", json=payload)

    @staticmethod
    def search_vectors(query, search_type, lat=None, lon=None, radius=None, user_id=None):
        """
        Broker 搜索接口 (核心中的核心)
        """
        if IS_MOCK_MODE:
            print(f"🔍 [Mock Search] Query: {query} | Type: {search_type}")
            
            # --- 场景 A: 查时空记忆 (Chronos Match) ---
            # 模拟搜到了 Elizabeth 的日记
            if search_type == 'chronos_match':
                return MockResponse({
                    "match_found": True,
                    "type": "Chronos_Match",
                    "candidate_code": "Candidate_E", # 脱敏代号
                    # 这是您要给同事看的"返回结构"：必须包含原文和时间
                    "event_context": "Thursday, Millington Hall. Seminar ran late... I saw him walk in... I smiled big and said 'Hey'. He turned bright red. Confirmed: adorable.",
                    "memory_timestamp": "2013-08-29T17:55:00",
                    "score": 0.92
                })
            
            # --- 场景 B: 查人 (General Match) ---
            # 模拟搜到了 Ice Queen (Chaney)
            elif "athlete" in query.lower() or "hockey" in query.lower():
                return MockResponse({
                    "match_found": True,
                    "type": "General_Match",
                    "user_data": {
                        "name": "Chaney (Candidate_C)",
                        "desc": "D1 Field Hockey Captain, Competitive, Intense.",
                        "vibe": "Ice Queen, Elite, High Standards"
                    },
                    "score": 0.88
                })

            # --- 场景 C: 没搜到 ---
            else:
                return MockResponse({"match_found": False, "message": "No high confidence match found."})

        # 真实请求
        payload = {
            "query": query, "type": search_type,
            "latitude": lat, "longitude": lon, "radius_km": radius,
            "requesting_user_id": user_id
        }
        return requests.post(f"{NODE_API_URL}/internal/search", json=payload)

    @staticmethod
    def propose_connection(from_id, to_id, encrypted_handle):
        if IS_MOCK_MODE:
            NodeClient._log_mock("Propose Connection", {"to": to_id})
            return MockResponse({"status": "proposed", "connectionId": "conn_mock_999"}, 201)
        
        # 真实请求...
        pass
    
    # ... 更多接口