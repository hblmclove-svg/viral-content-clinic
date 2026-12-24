#!/usr/bin/env python3
"""发布后漏斗归因：从真实表现数据反推下一轮动作，纯标准库实现。"""

import argparse
import csv
import json
import sys
from pathlib import Path

FIELDS = {
    "title": ["title", "标题", "文章标题", "作品标题"],
    "platform": ["platform", "平台"],
    "impressions": ["impressions", "曝光", "展现", "推荐量"],
    "reads": ["reads", "阅读", "阅读量", "播放", "播放量", "打开"],
    "completion_rate": ["completion_rate", "完读率", "完播率"],
    "shares": ["shares", "转发", "分享", "转发量"],
    "likes": ["likes", "点赞", "在看", "赞同"],
    "comments": ["comments", "评论", "评论量"],
    "favorites": ["favorites", "收藏", "收藏量"],
    "follows": ["follows", "涨粉", "新增关注"],
    "publish_time": ["publish_time", "发布时间", "日期"],
}


def norm_key(k):
    return k.strip().lower().replace(" ", "")


def get_num(row, key):
    for alias in FIELDS[key]:
        if alias in row and row[alias] not in (None, ""):
            raw = str(row[alias]).strip().replace(",", "").replace("%", "")
            try:
                v = float(raw)
                return v / 100 if ("%" in str(row[alias]) or (key == "completion_rate" and v > 1)) else v
            except ValueError:
                return None
    return None


def get_str(row, key):
    for alias in FIELDS[key]:
        if alias in row and row[alias] not in (None, ""):
            return str(row[alias]).strip()
    return None


def load_rows(path):
    text = Path(path).read_text(encoding="utf-8-sig")
    if path.lower().endswith(".json"):
        data = json.loads(text)
        return data if isinstance(data, list) else data.get("items", [data])
    return list(csv.DictReader(text.splitlines()))


def diagnose(row):
    title = get_str(row, "title") or "未命名内容"
    imp = get_num(row, "impressions")
    reads = get_num(row, "reads")
    comp = get_num(row, "completion_rate")
    shares = get_num(row, "shares")
    likes = get_num(row, "likes")
    comments = get_num(row, "comments")
    favs = get_num(row, "favorites")
    follows = get_num(row, "follows")

    ctr = (reads / imp) if (imp and reads is not None and imp > 0) else None
    share_rate = (shares / reads) if (reads and shares is not None and reads > 0) else None
    engage_rate = ((sum(x or 0 for x in (shares, likes, comments, favs))) / reads) if (reads and reads > 0 and any(x is not None for x in (shares, likes, comments, favs))) else None
    follow_rate = (follows / reads) if (reads and follows is not None and reads > 0) else None

    issues, actions = [], []
    if imp is not None and imp < 1000:
        issues.append("冷启动曝光不足（<1000），分发量没跑开")
        actions.append("先查选题受众面和发布时间，再谈标题优化；换更具体的痛点场景重发")
    if ctr is not None and ctr < 0.03:
        issues.append(f"点击率 {ctr:.1%} 偏低（<3%），标题/封面没有点开理由")
        actions.append("只改标题与封面做 A/B 对照：补具体锚点 + 反差/疑问，正文不动")
    if comp is not None and comp < 0.30:
        issues.append(f"完读/完播 {comp:.1%} 偏低（<30%），开头或中段掉读")
        actions.append("重写前 100 字钩子，删掉铺垫；长段拆短并加小标题，一次只测开头")
    if share_rate is not None and share_rate < 0.005:
        issues.append(f"转发率 {share_rate:.2%} 偏低（<0.5%），缺少可分享的社交货币")
        actions.append("补一条可截图转发的明确观点、清单或数据，让转发者能『借它表达自己』")
    if engage_rate is not None and engage_rate < 0.02:
        issues.append(f"互动率 {engage_rate:.2%} 偏低（<2%），读者没有评论/收藏动机")
        actions.append("结尾加一个具体问题或可收藏清单，别只写『欢迎留言』")
    if follow_rate is not None and follow_rate < 0.002:
        issues.append(f"涨粉率 {follow_rate:.2%} 偏低（<0.2%），内容与账号长期价值关联弱")
        actions.append("在开头点明账号持续提供什么，结尾给出关注的具体理由")

    if not issues:
        issues.append("已有指标均达到经验阈值，无显著漏斗瓶颈")
        actions.append("保留当前选题与结构，下一条只换一个变量继续验证")

    def pct(v):
        return f"{v:.1%}" if v is not None else "未知"

    return {
        "title": title,
        "platform": get_str(row, "platform") or "未知",
        "publish_time": get_str(row, "publish_time") or "未知",
        "metrics": {
            "impressions": imp, "reads": reads, "completion_rate": comp,
            "ctr": ctr, "share_rate": share_rate, "engage_rate": engage_rate, "follow_rate": follow_rate,
        },
        "diagnosis": issues,
        "next_actions": actions,
        "summary_text": (
            f"《{title}》 曝光 {imp if imp is not None else '未知'} / 阅读 {reads if reads is not None else '未知'} / "
            f"完读 {pct(comp)} / 点击 {pct(ctr)} / 转发 {pct(share_rate)} / 互动 {pct(engage_rate)} / 涨粉 {pct(follow_rate)}"
        ),
    }


def main():
    ap = argparse.ArgumentParser(description="发布数据漏斗归因")
    ap.add_argument("input", help="CSV 或 JSON 数据文件路径")
    ap.add_argument("--format", choices=["text", "json"], default="text")
    args = ap.parse_args()

    rows = load_rows(args.input)
    diagnostics = [diagnose(r) for r in rows]
    out = {"count": len(diagnostics), "items": diagnostics}
    if args.format == "json":
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return

    print("=== 发布复盘 · 漏斗归因 ===")
    print("说明：阈值是经验诊断线，不是平台官方标准；缺字段标为未知，不做推算。\n")
    for i, d in enumerate(diagnostics, 1):
        print(f"{i}. {d['summary_text']}  [平台 {d['platform']} / 发布 {d['publish_time']}]")
        for s in d["diagnosis"]:
            print(f"   诊断：{s}")
        for a in d["next_actions"]:
            print(f"   动作：{a}")
        print()
    if len(diagnostics) > 1:
        print("=== 横向对照 ===")
        best = max(diagnostics, key=lambda d: (d["metrics"]["reads"] or 0))
        print(f"阅读最高：{best['title']}（{best['metrics']['reads'] if best['metrics']['reads'] is not None else '未知'}）")
        print("建议：下一条只复用该篇的一个可迁移变量（选题角度 / 标题结构 / 开头写法），其余保持不变，便于归因。")


if __name__ == "__main__":
    main()
