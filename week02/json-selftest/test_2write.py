import json

raw = '''
{
    "title": "供应商集中度与商业信用",
    "authors": ["杨旭", "王二", "张三"],
    "year": 2026,
    "is_published": false,
    "journal": null
}
'''

data = json.loads(raw)

# —— 第 1 步：先直接取，观察崩溃 ——
print(data["authors"][1])   # 第 2 位作者（下标从 0 数）
print(data["year"])

# —— 第 2 步：把 authors 改成 null，复现 TypeError ——
data["authors"] = None
# print(data["authors"][0])   # 先注释掉这行，单独取消注释运行一次，看报错原文

# —— 第 3 步：or [] 兜底 ——
authors = data.get("authors") or []
print("兜底后作者数:", len(authors))
print("取第 2 位:", authors[1] if len(authors) > 1 else "作者不足 2 位")

# —— 第 4 步：journal 是 null，安全取默认值 ——
print("期刊:", data.get("journal") or "未提及")