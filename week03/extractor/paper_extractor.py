import os
import json
from openai import OpenAI

client = OpenAI(api_key=os.getenv("DEEPSEEK_API_KEY"),
                base_url="https://api.deepseek.com")

SYSTEM = ("你是论文信息提取器。只输出一个JSON对象，不要任何解释。"
          "字段：title、authors（数组）、method、conclusion。"
          "原文没有的信息填『未提及』，禁止编造。")

REQUIRED = {"title", "authors", "method", "conclusion"}

def validate(data):
    errs = []
    if set(data.keys()) != REQUIRED:
        errs.append(f"字段不符：多了{set(data)-REQUIRED}，少了{REQUIRED-set(data)}")
    if not isinstance(data.get("authors"), list):
        errs.append(f"authors应为数组，实际是{type(data.get('authors')).__name__}")
    for k in ("title", "method", "conclusion"):
        if not isinstance(data.get(k), str):
            errs.append(f"{k}应为字符串")
    return errs

def extract_once(abstract):
    resp = client.chat.completions.create(
        model="deepseek-flash",
        messages=[{"role": "system", "content": SYSTEM},
                  {"role": "user", "content": f"提取这段摘要，输出JSON：\n{abstract}"}],
        response_format={"type": "json_object"},
        temperature=0,
    )
    data = json.loads(resp.choices[0].message.content)
    errs = validate(data)
    if errs:
        raise ValueError("；".join(errs))
    return data

def extract(abstract):
    """带一次自愈的重试版。返回 (data, 第几次成功)；彻底失败返回 (None, 2)"""
    messages = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": f"提取这段摘要，输出JSON：\n{abstract}"}]
    for attempt in (1, 2):
        resp = client.chat.completions.create(
            model="deepseek-flash", messages=messages,
            response_format={"type": "json_object"}, temperature=0)
        raw = resp.choices[0].message.content
        try:
            data = json.loads(raw)
            errs = validate(data)
        except json.JSONDecodeError as e:
            errs = [f"不是合法JSON：{e}"]
        if not errs:
            return data, attempt
        messages.append({"role": "assistant", "content": raw})
        messages.append({"role": "user", "content":
            "你上次的输出不合格：" + "；".join(errs) +
            "。请修正后只输出一个符合要求的JSON对象，不要其他文字。"})
    return None, 2

ABSTRACT = """在绿色转型与智能技术深度融合的背景下，
生成式人工智能（GAI）被视为提升绿色投资效率的重要工具。
然而，消费者对GAI参与绿色生产过程的保留态度可能引发需求侧摩擦，
从而影响企业的技术采纳与运营决策。
本文构建了一个由制造商与零售商组成的博弈模型，
引入消费者对GAI参与绿色生产过程的信任异质性，
系统分析了GAI在绿色生产中的采纳决策及其对企业定价、绿色投入、市场表现和环境效益的影响机制。研究表明，
制造商是否采纳GAI取决于GAI带来的绿色投资效率增益、GAI技术实施成本、需求侧反应与行业环境之间的综合权衡。进一步地，制造商采纳GAI能够通过环境质量提升和市场扩张改善零售商利润、消费者剩余与环境效益，
表明GAI在绿色转型中的应用具有超越企业自身利润的正向外部性。
本文为企业制定绿色数字化战略及政府推动绿色智能技术应用提供了理论参考。企业绿色转型中生成式人工智能的采纳决策研究 
马亚倩1李健1崔迪2王亚静3,4。"""
GOLDEN = [
    {"abstract": ABSTRACT, "title": "企业绿色转型中生成式人工智能的采纳决策研究",
     "authors": ["马亚倩", "李健", "崔迪", "王亚静"]},
    {"abstract": "本文从工业工程视角出发，系统提出供应链智能化升级路径：通过人机操作分析与设施规划实现生产制造的柔性化与自动化；运用区块链溯源、层次分析法及智能仓储系统推进采购与仓储的数字化协同；基于C2M模式与需求预测模型构建全渠道销售与需求驱动的精准供应链；以清洁生产与废料循环利用构建绿色供应链闭环管理体系，为皮革制品行业高质量发展提供理论参考与实践指导。", "title": "智能制造背景下皮革制品行业供应链升级路径研究",
     "authors": ["王维荣"]},
    {"abstract":"“双碳”目标和绿色发展理念的推进，使得制造业转型中绿色供应链与环境成本管理的协同变得越发关键。本文以徐工集团为研究对象，结合产品全生命周期视角，分析其环境成本管理的现实情况，发现存在核算体系不健全、管控碎片化、投入与效益失衡等问题，并针对这些问题提出了优化方向。研究表明，依托绿色供应链实现全流程管控，有助于显著改善环境成本管理水平，在经济与环境之间取得更好平衡，也可为同类制造企业的绿色转型提供参考。", "title": "绿色供应链视角下制造业企业环境成本管理研究——以徐工集团为例",
     "authors": ["李晗晗","傅丽宇","田美","刘智宇"]},
    {"abstract": "在信息技术迅猛发展和数字化转型深度推进的背景下，供应链数字化是企业提升核心竞争力、优化资源配置的关键路径。营运资金则是企业经营的核心保障，其管理效率关乎企业的可持续发展。文章以家电行业龙头A企业为研究对象，梳理其供应链数字化转型的动因与实施路径，结合要素与渠道双视角，探究供应链数字化转型背景下企业营运资金管理的动态情况，并提出优化建议，为同行业家电企业提供参考。", "title": "供应链数字化背景下A企业的营运资金管理研究",
     "authors": ["丁亚轩"]},
    {"abstract": "造纸是用水与废水排放都高度集中的行业，长期以来，企业的环境成本按末端治理口径核算，上游设计与原料采购、下游回收环节产生的成本没有纳入核算，导致成本管控碎片化、片面化问题突出。本文依托甘肃省高等学校创新基金项目“绿色供应链视域下兰州高污染企业环境成本管理研究”开展研究，基于绿色供应链框架，梳理造纸企业环境成本在核算、协同、投入、闭环四方面的管理缺口，重构绿色供应链视域下的管理框架，并提出全链条优化对策，将环保成本管控从生产端延伸至供应链全程。", "title": "绿色供应链视域下造纸企业环境成本管理研究",
     "authors": [ "刘敏"]},
]
def build_input(g):
    parts = []
    if g["title"] is not None:
        parts.append("标题：" + g["title"])
    if g["authors"]:
        parts.append("作者：" + "、".join(g["authors"]))
    parts.append("摘要：" + g["abstract"])
    return "\n".join(parts)

def score():
    hit = 0
    for i, g in enumerate(GOLDEN):
        print(f"正在测第 {i+1} 条：{g['title']}")
        d, n = extract(build_input(g))
        if d is None:
            print("  不合格→人工")
            continue
        title_ok = (g["title"] is None) or (d["title"] == g["title"])
        authors_ok = (set(d["authors"]) == set(g["authors"])
                      if g["authors"] else d["authors"] in ([], ["未提及"]))
        if title_ok and authors_ok:
            hit += 1
            print(f"  ✓ 通过（第{n}次）")
        else:
            print(f"  ✗ title_ok={title_ok} authors_ok={authors_ok}")
            print(f"    期望 authors={g['authors']!r} 实际={d['authors']!r}")
    print(f"内容准确率：{hit}/{len(GOLDEN)}")
if __name__ == "__main__":
    print("=== 验收1+2：连续10次，格式与字段全检 ===")
    ok = 0
    for i in range(10):
        d, n = extract(GOLDEN)
        if d is not None:
            ok += 1
            tag = f"  ←第{n}次才过" if n > 1 else ""
            print(f"{i+1}. 通过  authors={d['authors']}{tag}")
        else:
            print(f"{i+1}. 两次都没过 → 转人工")
    print(f"结果：{ok}/10")

    print("=== 验收3：标准答案集 ===")
    score()