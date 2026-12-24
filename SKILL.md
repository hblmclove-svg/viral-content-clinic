---
name: viral-content-clinic
slug: viral-content-clinic
displayName: 爆款内容体检与复盘
summary: 发布前给公众号、小红书、抖音等稿件做量化体检与逐条改法，发布后用真实数据做漏斗归因。
version: 1.0.0
description: 爆款内容体检与复盘：在发布前给公众号、小红书、抖音、视频号、知乎的选题和成稿做量化打分与逐条改法，在发布后用阅读、完读、转发、涨粉数据做漏斗归因并反推下一轮动作。当用户说「这篇能爆吗」「帮我审一下标题/稿件」「爆款质检」「去 AI 味」「阅读量低怎么办」「完读率差」「这篇为什么没火」「帮我复盘数据」「给几个能爆的标题打分」时使用。只做质检、改写建议与数据复盘，不从零代写整篇原创稿，也不做账号定位或全平台选题库搭建。
tags: [内容创作, 自媒体, 爆款, 文案质检, 数据复盘, 公众号, 小红书, 抖音]
license: MIT
agent_created: true
---

# 爆款内容体检与复盘

## 用途

为自媒体内容提供「发布前验收 → 发布后归因」的闭环：用确定性脚本把标题、开头钩子、结构密度、AI 味、合规风险量化成可复现的分数与行级问题，再按平台规律给出可直接替换的改法；发布后用真实数据反推是选题、标题、开头还是转化环节出了问题。

与「生成型」爆款写作技能互补：已有初稿或已有数据时使用本技能，不从零写整篇稿。

## 模式判定

| 用户手上的东西 | 模式 | 主用资源 |
|---|---|---|
| 已有初稿 / 成稿，发布前想验收 | A 成稿质检 | `scripts/audit_copy.py`、`references/rewrite-patterns.md`、`assets/report-template.md` |
| 只有选题或几个标题候选，还没写 | B 选题预检 | `scripts/audit_copy.py --mode precheck`、`references/platform-playbooks.md` |
| 已发布，有阅读/完读/转发/涨粉等数据 | C 发布复盘 | `scripts/review_performance.py`、`assets/sample_metrics.csv` |

平台未说明时，按内容特征推断并先声明推断依据；仍不确定则按公众号规则处理并注明。平台差异见 `references/platform-playbooks.md`。

## 模式 A：成稿质检

1. 确认平台与核心目标（转发 / 完读 / 涨粉 / 转化），缺失时按 `references/platform-playbooks.md` 的默认目标执行，并在报告里写明假设。
2. 运行质检脚本，输入文件支持 Markdown 或纯文本，传 `-` 表示从标准输入读取：

```bash
python3 scripts/audit_copy.py <稿件路径> --platform wechat --format text
python3 scripts/audit_copy.py <稿件路径> --platform xiaohongshu --format json
```

   平台取值为 `wechat` / `xiaohongshu` / `douyin` / `shipinhao` / `zhihu`。脚本输出总分、五维分、行级问题（带 `code` 与 `severity`）以及优先修复顺序。
3. 按 `references/rewrite-patterns.md` 把每个 `code` 对应的改法落到具体句子上，先修 `P0`（合规与标题硬伤），再修 `P1`（钩子与结构），最后处理 `P2`（表达质感）。
4. 按 `assets/report-template.md` 输出体检报告，必须包含：总分与五维分、Top 5 必改项（原文 / 问题 / 改法 / 改后示例）、可直接替换的标题 3 个、开头改写 1 版、结尾互动或转化句 1 版、发布前核对清单。
5. 改完后对改稿复跑脚本，在报告中写明改前与改后分数；分数未提升时说明原因，不强行报喜。

## 模式 B：选题预检

1. 把每个候选标题或一句话选题单独成行写入临时文件，或逐条通过标准输入传给脚本：

```bash
python3 scripts/audit_copy.py - --mode precheck --platform wechat --format text
```

2. 对照 `references/platform-playbooks.md` 的选题信号与标题公式，逐条给出「保留 / 改写 / 毙掉」判定和理由，不凑数。
3. 输出打分表（钩子强度、具体度、受众锚点、合规风险、传播锚点），对保留项补 2 个不同角度的备选标题，并指明最该先写的一条。

## 模式 C：发布复盘

1. 收集真实表现数据，字段与示例见 `assets/sample_metrics.csv`；缺字段一律标注「未知」，不推算、不编造。
2. 运行复盘脚本：

```bash
python3 scripts/review_performance.py <数据文件> --format text
python3 scripts/review_performance.py <数据文件> --format json
```

3. 按脚本诊断的漏斗环节（曝光 → 点击 → 完读 → 互动 → 涨粉）给出归因：是选题不广、标题不点、开头留不住、正文掉读，还是结尾没给行动理由。
4. 输出下一轮动作清单：保留什么、停做什么、下一条要测的单一变量（一次只改一个变量，便于对照）。同时对照 `references/platform-playbooks.md` 的推荐机制解释原因。

## 硬规则

- 脚本分数是诊断线索，不是绝对判决；可确定性检查交给脚本，观点质量、事实准确性与专业判断由助手补充。
- 不编造平台数据、阅读量、爆款案例或引用；没有真实数据时直接说明缺什么，不虚构。
- 改稿只改表达与结构，不擅自改动事实、数字、限定条件和当事人原意；医疗、金融、法律等断言标为「待人工核实」。
- 不承诺「必爆」，不使用虚假承诺、诱导分享、绝对化用语与焦虑营销；合规红线见 `references/platform-playbooks.md`。
- 报告用中文，行号与原文引用必须与输入一致；落盘文件前确认目标路径，不覆盖用户原稿。

## 资源

- `scripts/audit_copy.py`：成稿质检与选题预检，零第三方依赖，支持文本 / JSON 输出。
- `scripts/review_performance.py`：发布数据漏斗归因，零第三方依赖，支持 CSV / JSON 输入。
- `references/platform-playbooks.md`：各平台推荐机制、标题公式、结构范式、合规红线。
- `references/rewrite-patterns.md`：质检问题码 → 具体改法与正反例对照表。
- `assets/report-template.md`：体检报告输出模板。
- `assets/sample_metrics.csv`：复盘数据示例与字段说明。
