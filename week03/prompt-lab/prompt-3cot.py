import os
import json
from openai import OpenAI

client = OpenAI(api_key=os.getenv("DEEPSEEK_API_KEY"),
                base_url="https://api.deepseek.com")

def ask(messages, **kw):
    resp = client.chat.completions.create(model="deepseek-flash",
                                          messages=messages, **kw)
    return resp
# ---- 模板 9 行贴在这里 ----

Q = ("某公司三季度签了采购和服务合同共 45 份。"
     "采购合同每份逾期 90 天，服务合同每份逾期 30 天，"
     "合计逾期 3150 天。问两类合同各多少份？")
# 正确答案：采购 30 份，服务 15 份

print("【A：直接要答案】")
for i in range(3):
    r = ask([{"role": "user", "content": Q + " 只给数字，不要过程。"}])
    print(f"第{i+1}次 out={r.usage.completion_tokens}：",
          r.choices[0].message.content[:80])

print("\n【B：先推理再作答】")
for i in range(3):
    r = ask([{"role": "user",
              "content": Q + " 先一步步推理，最后单独一行输出『答案：采购合同X份，服务合同Y份』。"}])
    print(f"第{i+1}次 out={r.usage.completion_tokens}：",
          r.choices[0].message.content[:80])
    if i == 0:
        print("完整推理过程：\n" + r.choices[0].message.content)