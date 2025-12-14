# src/ai-brain/models.py
class Agent:
    def __init__(self, name, model, instructions, tools=None):
        self.name = name
        self.model = model
        self.base_instructions = instructions
        self.tools = tools if tools else []