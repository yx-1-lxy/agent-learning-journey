import os
import json
from openai import OpenAI

client = OpenAI(api_key=os.getenv("DEEPSEEK_API_KEY"),
                base_url="https://api.deepseek.com")

def ask(messages, **kw):
    resp = client.chat.completions.create(model="deepseek-flash",
                                          messages=messages, **kw)
    return resp
EXAMPLES = [
    ("三天就到，包装完好，价格实惠", "正面|物流快|性价比高"),
    ("客服态度差，不会再买了", "负面|态度差|复购意愿低"),
]
NEW = "供应商样品和合同一致，但开票速度有点慢"

print("【A：zero-shot，只描述格式】")
r_a = ask([{"role": "user",
            "content": f"把评论转成『情感|要点1|要点2』格式，情感取 正面/中性/负面：\n{NEW}"}])
print(r_a.choices[0].message.content)
print(f"tokens: in={r_a.usage.prompt_tokens} out={r_a.usage.completion_tokens}")
print("\n【B：few-shot，3 组例子打底】")
msgs = [{"role": "system", "content": "把用户评论转成『情感|要点1|要点2』格式。"}]
for q, a in EXAMPLES:
    msgs.append({"role": "user", "content": q})        # 例子也是消息！
    msgs.append({"role": "assistant", "content": a})   # 标准答案放 assistant 位
msgs.append({"role": "user", "content": NEW})
r_b = ask(msgs)
print(r_b.choices[0].message.content)
print(f"tokens: in={r_b.usage.prompt_tokens} out={r_b.usage.completion_tokens}")