CONFIG_TEMPLATE = """# LLM provider config
llm:
  # 可选: openai / gemini
  provider: "openai"
  model: "gpt-4.1-mini"
  timeout_seconds: 60

  openai:
    # OpenAI-compatible endpoint, usually ends with /v1
    base_url: "https://api.openai.com/v1"
    api_key: "REPLACE_WITH_OPENAI_COMPATIBLE_KEY"

  gemini:
    # Gemini endpoint, usually ends with /v1beta
    base_url: "https://generativelanguage.googleapis.com/v1beta"
    api_key: "REPLACE_WITH_GEMINI_KEY"
"""


CONSTRAINTS_TEMPLATE = """# 全局条件约束

## 习惯区
- 起床时间：
- 睡觉时间：
- 身份描述（如上班族/研究生）：
- 饮食习惯（是否吃早饭等）：

## 强制区
- 固定必须遵守的时间段（如上班、课程）：

## 客观区
- 外部对象可用时间（如游泳馆、澡堂等）：
"""

