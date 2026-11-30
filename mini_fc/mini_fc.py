import os                         # 读取 .env 里的环境变量
import json                       # 解析 arguments，序列化工具结果
import uuid                       # 生成 trace_id，做全链路关联
import copy                       # 负例测试时复制工具定义
from openai import OpenAI          # 导入 OpenAI 兼容 SDK，用来调千问
from dotenv import load_dotenv     # 导入 .env 读取工具

load_dotenv("qwen_config.env")
# 把 .env 内容加载进当前进程

client = OpenAI(                   # 创建 API 客户端
    base_url=os.getenv("OPENAI_BASE_URL"),  # 千问百炼的 OpenAI 兼容地址
    api_key=os.getenv("OPENAI_API_KEY"),    # 百炼 API Key
    timeout=60.0,                  # 单次请求超时 60 秒，避免卡太久
)                                  # 客户端创建结束

MODEL = os.getenv("OPENAI_MODEL", "qwen-plus")  # 默认模型用 qwen-plus
TRACE_ID = uuid.uuid4().hex         # 本次运行的全链路 trace_id

INDICATORS = {"W001": "采购集中度"}  # 指标字典：代码校验白名单

TOOL = {                           # 工具定义：给模型看的“菜单”
    "type": "function",            # Function Calling 固定类型
    "function": {                  # 函数体开始
        "name": "compute_indicator",           # 函数名，名字即语义
        "description": (                       # 描述里写单位、边界和禁令
            "计算采购集中度。只返回工具计算结果；"  # 禁止自己算
            "数据缺失返回 NO_DATA；不得根据自身知识估算。单位：百分比(0-100)。"  # 缺数不补数
        ),                                     # 描述结束
        "parameters": {                        # JSON Schema 参数定义
            "type": "object",                  # 参数整体是对象
            "properties": {                    # 字段列表开始
                "indicator_id": {"type": "string", "enum": list(INDICATORS)},  # 枚举优于自由文本
                "time_window": {"type": "string", "enum": ["latest"]},        # 时间窗也枚举
            },                                 # 字段列表结束
            "required": ["indicator_id"],      # 只保留必要字段
        },                                     # parameters 结束
    },                                         # function 结束
}                                              # TOOL 结束

SYSTEM = (                                     # 系统提示词：数值纪律
    "你是严谨的采购分析助手。只能引用工具返回的数值；"  # 数字只能来自工具
    "工具返回 status != OK 或 value 为 null 时，必须明确说数据缺失，不得估算。"  # 缺数不编
)                                              # 提示词结束


def log(step, payload):                        # 追加一行留痕
    with open("trace.jsonl", "a", encoding="utf-8") as f:  # append-only，只追加不修改
        f.write(json.dumps(                    # 把字典转成 JSON 字符串
            {"trace_id": TRACE_ID, "step": step, "payload": payload},  # 关联ID+步骤+内容
            ensure_ascii=False,                # 中文不转成 \uXXXX
        ) + "\n")                              # 一行一条记录


def validate(args):                            # 参数校验层：模型说了不算
    if not isinstance(args, dict):             # 类型检查：必须是对象
        return "ARGUMENTS_NOT_OBJECT"          # 返回可操作错误码
    if "indicator_id" not in args:             # 必填检查
        return "MISSING_INDICATOR_ID"          # 告诉模型缺哪个字段
    iid = args["indicator_id"]                 # 取出指标 ID
    if iid not in INDICATORS:                  # 枚举检查：是否在白名单
        return f"indicator_id '{iid}' 不在指标字典中，可用值：{' '.join(INDICATORS)}"  # 给出可用值
    if args.get("time_window", "latest") != "latest":  # 约束检查
        return "time_window 只支持 latest"     # 返回具体错误
    return None                                # None 表示校验通过


def compute_indicator(args, missing=False):    # mock 计算函数
    if missing:                                # 缺数用例开关
        return {"status": "NO_DATA", "value": None, "message": "上游缺数"}  # 不返回数字
    return {                                   # 正常用例返回值
        "indicator_id": args["indicator_id"],  # 回填请求的指标 ID
        "name": INDICATORS[args["indicator_id"]],  # 回填指标名称
        "status": "OK",                        # 标记成功
        "value": 48.1,                         # 目标数字：48.1
        "unit": "%",                           # 单位写进结果
        "source": "mock",                      # 来源标记，便于追溯
    }                                          # 返回值结束


def tool_msg(call_id, payload):                # 构造 tool 消息
    return {                                   # 返回字典
        "role": "tool",                        # 固定 role=tool
        "tool_call_id": call_id,               # 必须对应 tool_call.id
        "content": json.dumps(payload, ensure_ascii=False),  # content 必须是字符串
    }                                          # 字典结束


def run(question, missing=False, loose_schema=False):  # 跑一次完整链路
    tools = [TOOL]                             # 默认只挂一个工具
    if loose_schema:                           # 错误 ID 负例：故意放开 enum
        tools = [copy.deepcopy(TOOL)]          # 深拷贝，避免污染原定义
        tools[0]["function"]["parameters"]["properties"]["indicator_id"].pop("enum", None)  # 删除枚举限制
    messages = [                               # 构造初始消息列表
        {"role": "system", "content": SYSTEM}, # 第 1 条：规则
        {"role": "user", "content": question}, # 第 2 条：用户问题
    ]                                          # 初始消息结束
    log("user", messages[-1])                  # 留痕用户提问
    for _ in range(3):                         # 最多 3 轮，防死循环
        rsp = client.chat.completions.create(  # 调用千问兼容 API
            model=MODEL,                       # 指定模型
            messages=messages,                 # 传入当前对话
            tools=tools,                       # 附上工具菜单
            tool_choice="auto",                # 让模型自己决定是否调用工具
            temperature=0,                     # 降低随机性，便于复现
        )                                      # 请求结束
        msg = rsp.choices[0].message           # 取出模型回复
        assistant = {"role": "assistant", "content": msg.content or ""}  # 转成 dict，content 防 None
        if msg.tool_calls:                     # 如果模型生成了 tool_call
            assistant["tool_calls"] = [        # 记录 tool_calls
                {"id": c.id, "type": "function",  # 调用 ID 和类型
                 "function": {"name": c.function.name, "arguments": c.function.arguments}}  # 函数名和参数字符串
                for c in msg.tool_calls        # 遍历每个工具调用
            ]                                  # 列表推导结束
        messages.append(assistant)             # 把 assistant 消息放回对话
        log("assistant", assistant)            # 留痕模型这一步
        if not msg.tool_calls:                 # 没有工具调用，说明进入叙事
            log("final", {"content": assistant["content"]})  # 留痕最终答案
            return assistant["content"]        # 返回最终文本
        for call in msg.tool_calls:            # 逐个处理工具调用
            try:                               # 尝试解析 arguments
                args = json.loads(call.function.arguments)  # 字符串转 dict
            except Exception:                  # 解析失败
                payload = {"error": "INVALID_JSON", "message": "arguments 不是合法 JSON，请重新生成，不要 markdown 代码块"}  # 可操作错误
            else:                              # 解析成功
                err = validate(args)           # 执行代码校验
                payload = (                    # 根据校验结果决定回填内容
                    {"error": "INVALID_PARAMETER", "message": err}  # 失败：错误回填
                    if err else compute_indicator(args, missing)    # 成功：执行 mock
                )                              # 回填内容确定
                if not err:                    # 成功执行才记录工具结果
                    log("tool_result", payload)  # 记录真实数字来源
            messages.append(tool_msg(call.id, payload))  # 结果/错误作为 tool 消息回填
            log("tool_message", payload)       # 留痕回填内容
    return "达到最大轮次仍未完成，请人工处理"  # 兜底，不让一条失败拖死整体


print("=== 1 正常链路 ===")                # 4 个空格
print(run("查一下 W001 的采购集中度，time_window 用 latest。"))
print("\n=== 2 错误指标ID（会自己修正或反问确认） ===")
print(run("查一下 M999 的采购集中度，time_window 用 latest。", loose_schema=True))
print("\n=== 3 数据缺失（不得编数） ===")
print(run("查一下 W001 的采购集中度，time_window 用 latest。", missing=True))

print("FILE_END_REACHED")
