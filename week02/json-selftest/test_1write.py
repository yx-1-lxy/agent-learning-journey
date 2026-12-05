import json
raw='''{"title":"供应链集中度与商业信用",
"authon":["杨旭","张三","李四"],
"year":2026,
"is_published":false,
"journal":null}'''
data = json.loads(raw)
print("解析成功")
print("字段数量:",len(data))
print("类型:",type(data))