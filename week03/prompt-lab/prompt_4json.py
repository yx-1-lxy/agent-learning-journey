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

ABSTRACT = ("本文以 2015-2024 年 A 股上市公司为样本，研究供应商集中度对贸易信贷的影响。"
            "采用面板固定效应模型，结果显示供应商集中度越高，企业获得的上游商业信用越多，"
            "是杨旭和刘欣悦写的"
            "该效应在融资约束强的企业中更明显。")

# ===== 第一轮：裸奔，只靠嘴说"输出JSON" =====
print("【第一轮：无 response_format】")
for i in range(5):
    r = ask([{"role": "user",
              "content": f"从摘要提取 title/authors/method/conclusion，输出JSON：\n{ABSTRACT}"}])
    txt = r.choices[0].message.content
    try:
        d = json.loads(txt)
        print(f"{i+1}. OK  字段: {sorted(d.keys())}")
    except json.JSONDecodeError as e:
        print(f"{i+1}. 挂了: {str(e)[:50]}")
        print(f"   开头80字: {txt[:80]!r}")   # 看是围栏？是寒暄？还是全角标点？

# ===== 第二轮：上协议层 =====
print("\n【第二轮：json_object + temperature=0】")
SYSTEM = ("你是论文信息提取器。只输出一个JSON对象，不要任何解释。"
          "字段：title、authors（数组）、method、conclusion。"
          "原文没有的信息填『未提及』，禁止编造。")
ok = 0
for i in range(5):
    r = ask([{"role": "system", "content": SYSTEM},
             {"role": "user", "content": f"提取这段摘要，输出JSON：\n{ABSTRACT}"}],
            response_format={"type": "json_object"},
            temperature=0)
    try:
        d = json.loads(r.choices[0].message.content)
        ok += 1
        print(f"{i+1}. OK  authors = {d['authors']}")   # 盯着这行看！
    except json.JSONDecodeError as e:
        print(f"{i+1}. 挂了: {e}")
print(f"第二轮通过 {ok}/5")