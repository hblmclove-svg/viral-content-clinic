#!/usr/bin/env python3
"""爆款内容质检：成稿五维打分与选题预检，纯标准库实现。"""

import argparse
import json
import re
import sys
from pathlib import Path

PLATFORMS = {
    "wechat": {"label": "公众号", "title": (14, 28), "hook": 120, "para": 140, "goal": "完读率 + 转发"},
    "xiaohongshu": {"label": "小红书", "title": (10, 20), "hook": 60, "para": 80, "goal": "点击率 + 收藏"},
    "douyin": {"label": "抖音口播", "title": (8, 20), "hook": 45, "para": 60, "goal": "3 秒留存 + 完播"},
    "shipinhao": {"label": "视频号", "title": (10, 24), "hook": 60, "para": 80, "goal": "完播 + 转发"},
    "zhihu": {"label": "知乎", "title": (15, 35), "hook": 150, "para": 200, "goal": "收藏 + 赞同"},
}

AI_CLICHES = [
    "在这个", "随着", "近年来", "众所周知", "不难发现", "值得一提的是", "值得注意的是",
    "总而言之", "综上所述", "总结来说", "换句话说", "不可否认", "归根结底",
    "首先", "其次", "最后", "一方面", "另一方面", "今天给大家分享", "今天就来看看",
    "接下来我们", "让我们一同", "赋能", "抓手", "闭环", "底层逻辑", "维度", "赛道",
    "深度解析", "全面解读", "一场关于", "不仅...而且", "既是...也是", "至关重要",
    "不言而喻", "量身定制", "打造", "助力",
]

VAGUE_WORDS = ["非常", "极其", "十分", "特别", "超级", "巨", "很", "超级棒", "大幅度", "显著"]

ABSOLUTE_WORDS = [
    "最好", "最佳", "最强", "最全", "最有效", "最便宜", "最值得",
    "第一", "唯一", "全网", "绝对", "100%", "百分百", "必看", "必爆", "必备",
    "震惊", "史上", "终极", "无敌", "稳赚", "包治", "零风险", "保证", "彻底", "永远",
]

BENIGN_ABS = ["第一印象", "第一时间", "第一步", "第一次", "第一年", "第一天", "第一个", "第一句", "第一点"]

RISK_WORDS = [
    "稳赚", "包治", "根治", "零风险", "保本", "内幕", "内部消息", "一夜暴富",
    "必涨", "稳过", "万能", "特效", "治愈率", "收益率", "稳赢",
]

ENGAGE_WORDS = [
    "转发抽奖", "不转不是", "点赞关注", "关注我", "点个在看", "私信领取", "私信我领",
    "扫码加", "加群领", "免费领取", "转发到", "转发给好友", "分享到朋友圈", "集赞",
]

HOOK_SIGNALS = [
    (r"[?？]", "疑问"),
    (r"\d", "数字"),
    (r"但是|却|反而|没想到|结果|其实", "反差转折"),
    (r"你|我|我们|自己", "人称代入"),
    (r"为什么|怎么|如何|哪些|什么", "提问式"),
    (r"踩坑|翻车|亏|省|赚|少花|多赚", "利益/代价"),
    (r"今天|昨天|上周|今年|凌晨|3年|5年|10年", "时间锚点"),
]

CONCRETE_SIGNALS = [
    (r"\d+(?:\.\d+)?(?:%|元|万|块|年|月|天|小时|分钟|步|条|个|次|倍|字|人)?", "具体数字"),
    (r"《[^》]+》", "作品/专名"),
    (r"[A-Za-z]{3,}", "英文专名"),
    (r"[" + "\u4e00-\u9fff" + r"]{2,}(?:市|省|区|县|镇|村|路|街)", "地名"),
]

AUDIENCE_WORDS = ["你", "我", "我们", "上班族", "宝妈", "学生", "老板", "新手", "打工人", "家长", "读者", "用户", "从业者", "创业者"]

CTA_SIGNALS = ["评论区", "留言", "说说你", "你怎么看", "转发给", "收藏", "关注", "点击", "回复", "私信", "下一期", "下一条"]

DIMENSIONS = ["title", "hook", "structure", "voice", "safety"]
DIM_LABELS = {"title": "标题钩子", "hook": "开头留存", "structure": "结构与密度", "voice": "表达质感", "safety": "传播与合规"}


def dedup(seq):
    seen, out = set(), []
    for x in seq:
        if x not in seen:
            seen.add(x)
            out.append(x)
    return out


def find_hits(text, words):
    return dedup([w for w in words if w in text])


def find_regex(text, patterns):
    return dedup([label for pat, label in patterns if re.search(pat, text)])


def add_issue(issues, dim, code, severity, penalty, line, excerpt, detail):
    issues.append({
        "dimension": dim,
        "code": code,
        "severity": severity,
        "penalty": penalty,
        "line": line,
        "excerpt": excerpt[:80],
        "detail": detail,
    })


def split_title_body(text):
    """返回 (标题, 正文行列表, 正文首行在原文件中的 1-based 行号)。"""
    lines = text.splitlines()
    title = ""
    body_lines = lines
    body_start = 1
    for idx, raw in enumerate(lines):
        s = raw.strip()
        if not s:
            continue
        if s.startswith("# "):
            title = s[2:].strip()
        elif len(s) <= PLATFORMS["wechat"]["title"][1] * 2 and not s.startswith((">", "-", "*", "1.")):
            title = s
        body_lines = lines[idx + 1:]
        body_start = idx + 2
        break
    return title, body_lines, body_start


def audit_draft(text, platform):
    cfg = PLATFORMS[platform]
    issues = []
    title, body_lines, body_start = split_title_body(text)
    body = "\n".join(body_lines).strip()
    plain = re.sub(r"[#*_>`\[\]()\-]", "", body)
    plain = re.sub(r"\n{2,}", "\n", plain)
    paragraphs = []
    cur_lines, cur_start = [], None
    for i, raw in enumerate(body_lines):
        clean = re.sub(r"[#*_>`\[\]()\-]", "", raw).strip()
        if clean:
            if cur_start is None:
                cur_start = body_start + i
            cur_lines.append(clean)
        elif cur_lines:
            paragraphs.append((cur_start, " ".join(cur_lines)))
            cur_lines, cur_start = [], None
    if cur_lines:
        paragraphs.append((cur_start, " ".join(cur_lines)))
    hook_zone = plain[:cfg["hook"]]
    all_text = (title + "\n" + plain).strip()
    def clean_abs(s):
        return re.sub("|".join(BENIGN_ABS), "", s)

    # 1. 标题
    if not title:
        add_issue(issues, "title", "T01", "P0", 12, 1, "", "未识别到标题，首行应为标题或以 # 开头")
    else:
        lo, hi = cfg["title"]
        if len(title) < lo:
            add_issue(issues, "title", "T02", "P1", 5, 1, title, f"标题 {len(title)} 字，{cfg['label']}建议 {lo}-{hi} 字，信息量不足")
        elif len(title) > hi:
            add_issue(issues, "title", "T02", "P1", 5, 1, title, f"标题 {len(title)} 字，{cfg['label']}建议 {lo}-{hi} 字，信息过载")
        anchor = find_regex(title, CONCRETE_SIGNALS)
        if not anchor:
            add_issue(issues, "title", "T03", "P1", 5, 1, title, "标题缺少数字、专名、人群或场景等具体锚点")
        signals = find_regex(title, HOOK_SIGNALS)
        if not signals:
            add_issue(issues, "title", "T04", "P1", 5, 1, title, "标题缺少疑问、反差、数字、利益或身份代入等钩子结构")
        abs_hits = find_hits(clean_abs(title), ABSOLUTE_WORDS)
        if abs_hits:
            add_issue(issues, "title", "T05", "P0", 10, 1, title, f"标题含绝对化/夸大词：{'、'.join(abs_hits)}")

    # 2. 开头钩子
    if len(plain) < 60:
        add_issue(issues, "hook", "H04", "P1", 6, body_start, plain[:40], "正文过短，不足以支撑内容诊断")
    else:
        if not find_regex(hook_zone, HOOK_SIGNALS):
            add_issue(issues, "hook", "H01", "P1", 6, body_start, hook_zone[:40], f"前 {cfg['hook']} 字未出现冲突、疑问、数字或利益信号，留存风险高")
        opener_line, opener = paragraphs[0] if paragraphs else (body_start, "")
        cliche_open = find_hits(opener, ["随着", "近年来", "在这个", "众所周知", "今天给大家分享", "今天就来", "背景"])
        if cliche_open:
            add_issue(issues, "hook", "H02", "P1", 5, opener_line, opener, f"开头套话：{'、'.join(cliche_open)}，建议首句直接给冲突或结论")
        if not any(w in hook_zone for w in AUDIENCE_WORDS):
            add_issue(issues, "hook", "H03", "P2", 2, body_start, hook_zone[:40], "开头缺少受众指向，读者不易代入")

    # 3. 结构与密度
    if len(plain) >= 500:
        subheads = sum(1 for l in body_lines if re.match(r"^\s*#{2,4}\s", l) or re.match(r"^\s*[一二三四五六七八九十]+[、.]", l))
        if subheads < 2:
            add_issue(issues, "structure", "S01", "P1", 5, 0, "", f"正文 {len(plain)} 字但小标题不足 2 个，扫读成本高")
    long_paras = []
    for line_no, p in paragraphs:
        if len(p) > cfg["para"]:
            long_paras.append((line_no, len(p), p[:40]))
    if long_paras:
        worst = max(long_paras, key=lambda x: x[1])
        add_issue(issues, "structure", "S02", "P1", 5, worst[0], worst[2],
                  f"{len(long_paras)} 段超过 {cfg['para']} 字（最长 {worst[1]} 字），建议拆段")
    sentences = [s for s in re.split(r"[。！？!?；;]", plain) if s.strip()]
    avg_sent = sum(len(s) for s in sentences) / max(len(sentences), 1)
    if avg_sent > 45:
        add_issue(issues, "structure", "S03", "P2", 3, 0, "", f"平均句长 {avg_sent:.0f} 字，建议压到 45 字内")
    concrete = dedup([m.group(0) for pat, _ in CONCRETE_SIGNALS for m in re.finditer(pat, plain)])
    if len(concrete) < 3:
        add_issue(issues, "structure", "S04", "P2", 3, 0, "", "全文具体锚点（数字/专名/案例）偏少，观点容易显得空")
    tail = plain[-160:]
    if not any(s in tail for s in CTA_SIGNALS):
        add_issue(issues, "structure", "S05", "P2", 2, body_start + len(body_lines) - 1, tail[-40:], "结尾缺少互动、收藏或关注理由")

    # 4. 表达质感
    cliche_hits = find_hits(all_text, AI_CLICHES)
    if cliche_hits:
        hit_line = next((body_start + i for i, l in enumerate(body_lines) if any(w in l for w in cliche_hits)), body_start)
        add_issue(issues, "voice", "V01", "P1", min(8, 2 + 2 * len(cliche_hits)), hit_line,
                  "、".join(cliche_hits[:4]), f"命中 {len(cliche_hits)} 个模板/AI 味表达，需换成具体说法")
    vague_hits = find_hits(all_text, VAGUE_WORDS)
    if len(vague_hits) >= 3:
        add_issue(issues, "voice", "V03", "P2", 3, 0, "、".join(vague_hits[:4]), "空泛程度词偏多，用可核验事实替换")
    if sum(all_text.count(k) for k in ("首先", "其次", "最后", "一方面", "另一方面")) >= 3:
        add_issue(issues, "voice", "V02", "P2", 3, 0, "", "模板化连接词密集，建议改用递进叙事或场景转场")

    # 5. 传播与合规
    abs_all = find_hits(clean_abs(all_text), ABSOLUTE_WORDS)
    if len(abs_all) > 1:
        add_issue(issues, "safety", "C01", "P0", 8, 0, "、".join(abs_all[:4]), "正文含绝对化/夸大表述，平台限流与投诉风险高")
    engage = find_hits(all_text, ENGAGE_WORDS)
    if engage:
        add_issue(issues, "safety", "C02", "P1", 5, 0, "、".join(engage[:4]), "含诱导互动/关注表述，按平台规则核查后保留合规写法")
    risk = find_hits(all_text, RISK_WORDS)
    if risk:
        add_issue(issues, "safety", "C03", "P0", 10, 0, "、".join(risk[:4]), "含高风险承诺词，须人工核实并删除无法兑现的断言")

    scores = {d: 20 for d in DIMENSIONS}
    for it in issues:
        scores[it["dimension"]] = max(0, scores[it["dimension"]] - it["penalty"])
    total = sum(scores.values())
    order = {"P0": 0, "P1": 1, "P2": 2}
    issues.sort(key=lambda x: (order[x["severity"]], -x["penalty"]))
    return {
        "mode": "audit",
        "platform": platform,
        "platform_label": cfg["label"],
        "goal": cfg["goal"],
        "total": total,
        "scores": scores,
        "issue_count": len(issues),
        "issues": issues,
        "stats": {"title_len": len(title), "body_chars": len(plain), "avg_sentence_len": round(avg_sent, 1), "paragraphs": len(paragraphs)},
    }


def precheck(text, platform):
    cfg = PLATFORMS[platform]
    candidates = [re.sub(r"^\s*(?:[-*]\s*|\d+[.、)]\s*)", "", l).strip() for l in text.splitlines() if l.strip()]
    results = []
    for cand in candidates:
        if not cand:
            continue
        score = 0
        signals = []
        hook = find_regex(cand, HOOK_SIGNALS)
        concrete = find_regex(cand, CONCRETE_SIGNALS)
        audience = [w for w in AUDIENCE_WORDS if w in cand]
        lo, hi = cfg["title"]
        risks = find_hits(cand, ABSOLUTE_WORDS + RISK_WORDS)
        score += min(20, 8 + 4 * len(hook))
        score += min(20, 6 + 5 * len(concrete))
        score += 15 if audience else 4
        score += 15 if (lo <= len(cand) <= hi) else 7
        score += 15 if any(w in cand for w in ["为什么", "怎么", "如何", "省", "赚", "避坑", "清单", "方法", "差距", "真相"]) else 5
        score += 15 if not risks else max(0, 15 - 15 * len(risks))
        score = min(100, score)
        verdict = "毙掉" if risks or score < 55 else ("保留" if score >= 75 else "改写")
        results.append({
            "candidate": cand,
            "score": score,
            "verdict": verdict,
            "hook_signals": hook,
            "concrete_anchors": concrete,
            "audience_anchor": audience,
            "risk_words": risks,
        })
    results.sort(key=lambda x: -x["score"])
    return {"mode": "precheck", "platform": platform, "platform_label": cfg["label"], "results": results}


def render_audit(res):
    lines = [
        f"=== 爆款内容体检 · {res['platform_label']} ===",
        f"总分：{res['total']}/100   目标：{res['goal']}",
        "五维分：" + " | ".join(f"{DIM_LABELS[d]} {res['scores'][d]}/20" for d in DIMENSIONS),
        f"统计：标题 {res['stats']['title_len']} 字，正文 {res['stats']['body_chars']} 字，平均句长 {res['stats']['avg_sentence_len']} 字，共 {res['stats']['paragraphs']} 段",
        f"问题数：{res['issue_count']}（按 P0→P1→P2 排序）",
        "",
    ]
    if not res["issues"]:
        lines.append("未命中确定性规则问题。仍需人工核对事实准确性、观点质量与平台合规。")
    for i, it in enumerate(res["issues"], 1):
        loc = f"第 {it['line']} 行" if it["line"] else "全文"
        lines.append(f"{i}. [{it['severity']}] {it['code']} · {DIM_LABELS[it['dimension']]} · 扣 {it['penalty']} 分 · {loc}")
        lines.append(f"   {it['detail']}")
        if it["excerpt"]:
            lines.append(f"   原文：{it['excerpt']}")
    return "\n".join(lines)


def render_precheck(res):
    lines = [f"=== 选题/标题预检 · {res['platform_label']} ===", ""]
    for i, r in enumerate(res["results"], 1):
        lines.append(f"{i}. [{r['verdict']}] {r['score']} 分 · {r['candidate']}")
        lines.append(f"   钩子信号：{'、'.join(r['hook_signals']) or '无'} | 具体锚点：{'、'.join(r['concrete_anchors']) or '无'} | 受众：{'、'.join(r['audience_anchor']) or '无'}")
        if r["risk_words"]:
            lines.append(f"   风险词：{'、'.join(r['risk_words'])}")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description="爆款内容质检与选题预检")
    ap.add_argument("input", help="稿件路径，传 - 表示从标准输入读取")
    ap.add_argument("--platform", choices=list(PLATFORMS), default="wechat")
    ap.add_argument("--mode", choices=["audit", "precheck"], default="audit")
    ap.add_argument("--format", choices=["text", "json"], default="text")
    args = ap.parse_args()

    text = sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf-8")
    res = audit_draft(text, args.platform) if args.mode == "audit" else precheck(text, args.platform)
    if args.format == "json":
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(render_audit(res) if args.mode == "audit" else render_precheck(res))


if __name__ == "__main__":
    main()
