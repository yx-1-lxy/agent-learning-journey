import os
from openai import OpenAI

client = OpenAI(api_key=os.getenv("DEEPSEEK_API_KEY"),
                base_url="https://api.deepseek.com")

def ask(history):
    resp = client.chat.completions.create(
        model="deepseek-flash",
        messages=history,
        temperature=0,
    )
    print("  回复:", resp.choices[0].message.content)
    print("  输入 token:", resp.usage.prompt_tokens, "→", resp.usage.total_tokens)
    return resp

# 实验 1：只说一次，模型"记住了"吗？
print("【第 1 轮】告诉他名字")
hist = [{"role": "user", "content": "请记住：我叫刘欣悦，在写 JSCM 论文"}]
r = ask(hist)

print("\n【第 2 轮 A】只发新问题，不带历史")
ask([{"role": "user", "content": "我叫什么名字？"}])   # 答不出来

print("\n【第 2 轮 B】把历史一起带上")
hist.append({"role": "assistant", "content": r.choices[0].message.content})
hist.append({"role": "user", "content": "我叫什么名字？"})
ask(hist)   # 答出来了