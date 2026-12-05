import os
import json
from openai import OpenAI

client = OpenAI(api_key=os.getenv("DEEPSEEK_API_KEY"),
                base_url="https://api.deepseek.com")

def ask(messages, **kw):
    resp = client.chat.completions.create(model="deepseek-flash",
                                          messages=messages, **kw)
    return resp

BUGGY_CODE = """
def avg_price(total, count):
    return total / count

items = load_data()
for i in range(len(items)):
    print(items[i + 1])

f = open("data.csv")
rows = f.read().split(",")
"""

user_turn = {"role": "user", "content": f"这段代码有什么问题？\n{BUGGY_CODE}"}

r1 = ask([user_turn])
print("=" * 20, "没有 System（对照组）")
print(r1.choices[0].message.content)

SYSTEM = ("你是资深代码审查专家。只输出两部分："
          "【问题】编号列表，每条一句话；【建议】对应修法。"
          "不说客套话，不解释概念。")
r2 = ask([{"role": "system", "content": SYSTEM}, user_turn])
print("=" * 20, "加了 System")
print(r2.choices[0].message.content)

print(f"对照组: in={r1.usage.prompt_tokens} out={r1.usage.completion_tokens}")
print(f"实验组: in={r2.usage.prompt_tokens} out={r2.usage.completion_tokens}")