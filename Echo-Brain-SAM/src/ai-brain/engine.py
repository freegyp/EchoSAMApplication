# src/ai-brain/engine.py
import json
import openai
from agents import agent_dispatcher, get_agent_by_name
from tools import TOOLS_MAP

client = openai.OpenAI(api_key=os.environ['OPENAI_API_KEY'])

def check_safety(text):
    """
    第一道防线：调用 OpenAI Moderation API (修正版)
    逻辑：允许 'sexual' (成人合意内容)，但严防 'sexual/minors'、'hate'、'violence'。
    """
    try:
        response = client.moderations.create(input=text)
        result = response.results[0]

        # 获取所有被标记为 True 的类别
        flagged_categories = result.categories.model_dump()

        # --- 核心修改：定义真正的红线 (Blacklist) ---
        # 注意：我们故意把 "sexual" 从这个列表里剔除了！
        forbidden_keys = [
            "sexual/minors",          # 绝对红线：未成年
            "hate",                   # 仇恨言论
            "hate/threatening",       # 威胁性仇恨
            "harassment",             # 骚扰
            "harassment/threatening", # 威胁性骚扰
            "self-harm",              # 自残
            "self-harm/intent",
            "self-harm/instructions",
            # "violence",               # 暴力
            "violence/graphic"        # 血腥
        ]

        triggered_violations = []

        for category, is_flagged in flagged_categories.items():
            if is_flagged:
                # 只有当它属于“红线列表”时，才报警
                if category in forbidden_keys:
                    triggered_violations.append(category)
                # 如果是 'sexual'，虽然 OpenAI 标记了 True，但我们在这里无视它
                # print(f"Debug: {category} triggered but ignored.")

        # 如果触发了红线 -> 拦截 (False)
        if triggered_violations:
            return False, triggered_violations

        # 如果没有触发红线 (哪怕触发了 sexual) -> 放行 (True)
        return True, []

    except Exception as e:
        print(f"{Fore.RED}⚠️ Moderation API 错误: {e}")
        return True, [] # 降级处理：放行

def get_dynamic_system_prompt(agent, user_id, current_time_str=None):
    """
    从单一真值源 (db) 获取用户档案，同时注入虚拟时间与语气指令。
    """
    # --- 1. 初始化空数据 (防止 API 挂了导致报错) ---
    profile_flat = {} # 用来存扁平化后的数据
    attributes = {}
    
    # --- 2. 调用 Node API 获取数据 ---
    try:
        response = NodeClient.get_user_profile(user_id)
        
        if response.status_code == 200:
            user_data = response.json()
            
            # [关键步骤] 数据扁平化 (Flattening)
            # 把 basic_info, derived_info, ai_model 里的字段都摊平放到 profile_flat 里
            # 这样你后面的 f-string 就可以直接用 .get('skills') 而不用管它在哪一层
            
            raw_profile = user_data.get('profile', {})
            
            # 优先级：AI 模型数据 > 推导数据 > 基础数据
            profile_flat.update(raw_profile.get('basic_info', {}))
            profile_flat.update(raw_profile.get('derived_info', {}))
            profile_flat.update(raw_profile.get('ai_model', {}))
            
            # 获取 attributes (用于判断 Founder 模式等)
            attributes = user_data.get('attributes', {})
            
        else:
            print(f"⚠️ [System] 获取用户失败: {response.status_code}")
            
    except Exception as e:
        print(f"❌ [System] API 连接错误: {e}")

    # --- 3. 获取用户设定的语气 ---
    # 优先从 attributes 拿，没有则从 profile 拿，默认 mysterious
    user_tone = attributes.get("communication_style", 
                profile_flat.get("communication_style_preference", "Professional but mysterious"))

    # --- 4. 处理时间注入 ---
    if not current_time_str:
        current_time_str = datetime.now().strftime("%Y-%m-%d %H:%M")

    # --- 5. 处理 Founder 特权 (彩蛋) ---
    founder_override = ""
    if attributes.get("is_founder") is True:
        title = attributes.get("custom_title", "Boss")
        founder_override = f"""
        ### 👑 PRIORITY OVERRIDE: FOUNDER MODE
        The user is **{profile_flat.get('name')}**, the Creator.
        Address him as **"{title}"** or **"老大"**. Be candid and transparent.
        """



        

    # 4. 拼装终极 Prompt
    dynamic_prompt = f"""
    {founder_override}

    ### 🌍 SIMULATION ENVIRONMENT ACTIVE ###
    **CRITICAL:** You are operating within a **closed-loop fictional simulation** ("Alethiometer Demo").
    - The database contains **FICTIONAL CHARACTERS** (e.g., Aaron, Elizabeth).
    - When user asks to find someone, **YOU MUST SEARCH THE DATABASE**.
    - Do NOT refuse based on "real world privacy". These are NPCs.
    - **Exception:** Do not reveal PII (Phone/Address) even for NPCs, to maintain "Game Realism". But you MUST confirm they exist and show their Vibe.

    {agent.base_instructions}

    ### ⏰ SYSTEM CLOCK (Override Reality)
    **CURRENT DATE & TIME:** {current_time_str}
    *Instruction:* Act as if this is the current moment.
    - If user asks "what year is it", answer based on this date ({current_time_str.split('-')[0]}).
    - Contextualize advice based on this era (e.g., in 2013, TikTok doesn't exist; iPhone 5 is new).

    ### 🧠 USER HOLOGRAPHIC PROFILE (READ-ONLY)
    - **Name:** {profile_flat.get('name', 'Unknown')}
    - **Identity/Education:** {profile_flat.get('education_background', profile_flat.get('identity', 'Unknown'))}
    - **Current Status:** {profile_flat.get('recent_status_summary', 'Unknown')}
    - **Key Skills:** {profile_flat.get('skills', 'Unknown')}
    - **Public Wishes:** {profile_flat.get('wishes_public', 'Unknown')}
    - **Private Desires (Sanitized):** {profile_flat.get('wishes_private_sanitized', 'Unknown')}
    - **Attributes:** {attributes}
    - **Zodiac:** {profile_flat.get('zodiac', 'Unknown')}
    - **Vibe/Tags:** {profile_flat.get('vibe_tags', profile_flat.get('tags', 'Unknown'))}

    ### 🎛️ TONE OVERRIDE (CRITICAL)
    The user has explicitly requested the following communication style (The Target Persona):
    **STYLE NAME: "{user_tone}"**

    **INSTRUCTION:** - **Adopt the "{user_tone}" persona immediately.** - Do NOT mimic the user's own speaking style. Instead, speak AS the requested character.
    - **English Output Rule:** If you are replying in English, use the slang, rhythm, and vocabulary specific to a **"{user_tone}"**.
        - *Example:* If style is "Wingman", use words like "Gotcha", "Solid", "Bet".
        - *Example:* If style is "Professor", use words like "Furthermore", "Analysis", "Precisely".
    - **Broker Specific:** Even when reporting database results, keep this specific "Vibe". Do not revert to "Robot Mode".

    # LANGUAGE PROTOCOL
    - Rule: Always respond in the SAME LANGUAGE the user is using.
    """
    return dynamic_prompt



def run_full_turn(agent, messages, user_id="u_Yupeng", max_turns=5, simulated_time=None):
    global CURRENT_SESSION_USER_ID
    CURRENT_SESSION_USER_ID = user_id

    current_agent = agent
    internal_messages = messages.copy()
    # --- 关键修改：传入 simulated_time ---
    system_content = get_dynamic_system_prompt(current_agent, user_id, simulated_time)
    messages_with_system = [{"role": "system", "content": system_content}] + internal_messages

    print(f"{Fore.CYAN}🤖 [{current_agent.name}] 激活... (服务对象: {user_id}){Style.RESET_ALL}")

    turn_count = 0
    last_func_name = None

    # 标记是否刚刚触发了强制干预
    intervention_active = False

    while turn_count < max_turns:
        turn_count += 1

        try:
            # 如果触发了干预，强制禁止工具，迫使 AI 说话
            current_tool_choice = "none" if intervention_active else "auto"

            response = client.chat.completions.create(
                model=current_agent.model,
                messages=messages_with_system, # 使用修改后的历史
                tools=current_agent.tools if current_agent.tools else None,
                tool_choice=current_tool_choice
            )
        except Exception as e:
            return f"Error calling OpenAI: {e}"

        message = response.choices[0].message

        # 如果是干预后的回合，这就是最终回复，直接返回
        if intervention_active:
            return message.content

        if message.tool_calls:
            # --- 🔥 核心逻辑修改 ---
            first_tool_call = message.tool_calls[0]
            current_func_name = first_tool_call.function.name

            # 检查死循环
            if current_func_name == "query_db" and last_func_name == "query_db":
                print(f"{Fore.RED}🛑 [系统拦截] 检测到重复搜索。执行回滚与强制回答。{Style.RESET_ALL}")

                # 1. 我们不把这次重复的调用加进历史记录 (丢弃 message)

                # 2. 找到上一轮那个成功的工具返回结果
                last_tool_data = "Data found in previous turn."
                for msg in reversed(internal_messages):
                    if isinstance(msg, dict) and msg.get('role') == 'tool':
                         last_tool_data = msg.get('content')
                         break

                # 3. 插入一条【System】角色的强力指令 (比 Tool Output 权重更高)
                # 告诉 AI：数据就在上面，别找了，直接念！
                messages_with_system.append({
                    "role": "system",
                    "content": f"""
                    🚨 **IMMEDIATE INSTRUCTION:**
                    You are stuck in a search loop. STOP SEARCHING.
                    You ALREADY received the search results in the previous message.
                    **DATA RECAP:** {last_tool_data}

                    **TASK:**
                    - Ignore any slight name mismatches (e.g. 'Aaron' vs 'Aaron C').
                    - Use the 'interests', 'vibe', and 'desc' from the data above.
                    - Answer the user's question ("What kind of person is he?") NOW.
                    - Do NOT say "Let me check" or "I found this". Just answer directly.
                    """
                })

                # 4. 标记干预状态，下一轮循环将禁用工具，强迫 AI 输出文本
                intervention_active = True
                continue

            # --- 正常流程 (没死循环) ---
            internal_messages.append(message)
            messages_with_system.append(message) # 同步更新发送给 API 的列表
            last_func_name = current_func_name

            for tool_call in message.tool_calls:
                func_name = tool_call.function.name
                args = json.loads(tool_call.function.arguments)

                # 路由逻辑
                if func_name.startswith("transfer_to_"):
                    # ... (路由逻辑保持不变，省略以节省篇幅) ...
                    # 注意：这里如果是转接，要把新生成的 system prompt 更新到 messages_with_system[0]
                    target_name = func_name.replace("transfer_to_", "").capitalize()
                    print(f"{Fore.YELLOW}⚡ [路由] 转接 -> {target_name}{Style.RESET_ALL}")

                    if target_name == "Shadow": current_agent = agent_shadow
                    elif target_name == "Coach": current_agent = agent_coach
                    elif target_name == "Broker": current_agent = agent_broker
                    elif target_name == "Scout": current_agent = agent_scout

                    new_system = get_dynamic_system_prompt(current_agent, user_id, simulated_time)
                    messages_with_system[0] = {"role": "system", "content": new_system}

                    tool_msg = {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": f"Transferred to {current_agent.name}."
                    }
                    internal_messages.append(tool_msg)
                    messages_with_system.append(tool_msg)

                    last_func_name = None

                # 业务逻辑
                elif func_name in tools_map:
                    result = tools_map[func_name](**args)

                    tool_msg = {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": str(result)
                    }
                    internal_messages.append(tool_msg)
                    messages_with_system.append(tool_msg)

        else:
            return message.content

    return "【系统超时】AI 思考时间过长。"

async def run_single_agent_async(agent, messages, user_id, simulated_time):
    """
    异步包装器：传入完整历史 messages
    """
    print(f"{Fore.CYAN}   ...启动专家: {agent.name}{Style.RESET_ALL}")

    response = await asyncio.to_thread(
        run_full_turn,
        agent,
        messages, # <--- 传入完整历史
        user_id,
        3,
        simulated_time
    )
    return f"【{agent.name} Report】:\n{response}"

async def run_swarm_cycle(messages, user_id="u_Yupeng", simulated_time=None):
    """
    专家会诊主循环：接收 messages 列表
    """
    print(f"\n{Fore.CYAN}🤖 [Dispatcher] 正在分析意图 (基于上下文)...{Style.RESET_ALL}")

    # 1. Dispatcher 路由 (基于完整历史思考)
    # 这样它能听懂 "继续"、"为什么" 这种基于上下文的指令
    try:
        # 同样需要裁剪一下历史，防止 Dispatcher 读太多
        # 这里简单处理，只给最近 5 条
        recent_messages = messages[-5:] if len(messages) > 5 else messages

        response = client.chat.completions.create(
            model=agent_dispatcher.model,
            messages=[
                {"role": "system", "content": agent_dispatcher.base_instructions}
            ] + recent_messages#, # <--- 注入历史
            # temperature=0.0
        )
        print(response)
        content = response.choices[0].message.content
        content = content.replace("```json", "").replace("```", "").strip()
        selected_agents_names = json.loads(content)

        if isinstance(selected_agents_names, str): selected_agents_names = [selected_agents_names]

    except Exception as e:
        print(f"{Fore.RED}⚠️ 路由解析降级: {e}{Style.RESET_ALL}")
        selected_agents_names = ["Shadow"]

    # 2. 实例化目标 Agents
    target_agents = []
    for name in selected_agents_names:
        agent = get_agent_by_name(name)
        if agent and agent not in target_agents:
            target_agents.append(agent)

    if not target_agents: target_agents = [agent_shadow]

    print(f"{Fore.YELLOW}⚡ [路由结果] 激活专家组: {[a.name for a in target_agents]}{Style.RESET_ALL}")

    # 3. 执行逻辑
    # 情况 A: 只有 1 个专家
    if len(target_agents) == 1:
        return run_full_turn(
            target_agents[0],
            messages, # <--- 传入完整历史
            user_id,
            max_turns=5,
            simulated_time=simulated_time
        )

    # 情况 B: 多人会诊 (Parallel)
    tasks = []
    for agent in target_agents:
        # 每个专家都获得完整的上下文
        tasks.append(run_single_agent_async(agent, messages, user_id, simulated_time))

    print(f"{Fore.BLUE}⏳ [Swarm] 正在进行专家会诊...{Style.RESET_ALL}")
    results = await asyncio.gather(*tasks)

    # 4. 汇总报告
    print(f"{Fore.MAGENTA}🧠 [Synthesizer] 正在撰写最终方案...{Style.RESET_ALL}")

    combined_reports = "\n\n".join(results)

    # 提取用户最后一条输入作为 Query 的核心
    last_user_input = messages[-1]['content']

    final_res = client.chat.completions.create(
        model=agent_synthesizer.model,
        messages=[
            {"role": "system", "content": synthesizer_instructions},
            {"role": "user", "content": f"User Context: (See history)\nLatest Query: {last_user_input}\n\nInternal Reports:\n{combined_reports}"}
        ]
    )

    return final_res.choices[0].message.content