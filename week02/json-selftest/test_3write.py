import os
import json
from openai import OpenAI

client = OpenAI(api_key=os.getenv("DEEPSEEK_API_KEY"),
                base_url="https://api.deepseek.com")

resp = client.chat.completions.create(
    model="deepseek-chat",
    messages=[{"role": "user", "content": "一个笼子里鸡兔共 35 头 94 只，各几只？"}],
)

# 先直接打印对象，看清它是什么类型
print(type(resp))
print(resp.choices[0].message.content)

# 方式 A：转成 dict 再排版（可能踩坑，见下）
print(json.dumps(resp.model_dump(), ensure_ascii=False, indent=2))

# 方式 B：SDK 自己输出 JSON 字符串（更稳，推荐）
print(json.dumps(json.loads(resp.model_dump_json()), ensure_ascii=False, indent=2))