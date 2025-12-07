# src/ai-brain/agents.py
from models import Agent
from instructions import *
from tools import query_db_def, log_memory_def, ...

agent_shadow = Agent(name="Shadow", model="gpt-5.1", instructions=shadow_instructions, tools=[query_db_def, update_profile_def, log_memory_def])
agent_broker = Agent(name="Broker", model="gpt-5.1", instructions=broker_instructions, tools=[query_db_def, update_profile_def])
agent_coach = Agent(name="Coach", model="gpt-5.1", instructions=coach_instructions, tools=[query_db_def, update_profile_def, vision_tool_def])
agent_scout = Agent(name="Scout", model="gpt-5.1", instructions=scout_instructions, tools=[vision_tool_def, update_profile_def])
agent_synthesizer = Agent("Synthesizer", "gpt-5-mini", synthesizer_instructions, [])

agent_dispatcher = Agent("Dispatcher", "gpt-5-mini", DISPATCHER_INSTRUCTIONS, [])

def get_agent_by_name(name):
    """工厂函数：根据名字找 Agent 实例"""
    name = name.strip().capitalize()
    if "Shadow" in name: return agent_shadow
    if "Coach" in name: return agent_coach
    if "Broker" in name: return agent_broker
    if "Scout" in name: return agent_scout
    return agent_shadow # 默认兜底