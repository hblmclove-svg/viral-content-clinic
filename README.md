# 爆款内容体检与复盘 · viral-content-clinic

> 发布前给选题和成稿做量化体检，发布后用真实数据做漏斗归因。
> 一个可直接安装到 WorkBuddy 的 Skill，也兼容 Claude Code / OpenClaw 等遵循 SKILL.md 标准的 Agent。

## 它解决什么问题

市面上的爆款内容技能大多在教「怎么写」，但真正卡住创作者的往往是另外两件事：

1. **稿子写完了，不知道能不能发** —— 标题没钩子、开头铺垫太长、AI 味套话、隐藏合规风险，靠感觉改不准。
2. **发出去没火，不知道该改哪儿** —— 是选题、标题、开头、转发锚点还是涨粉理由出了问题？

本技能补的就是这两段闭环，与「爆款写作 / 爆款选题」类技能叠加使用，不重复造轮子。

## 能力一览

| 模式 | 输入 | 输出 |
|---|---|---|
| A 成稿质检 | 公众号 / 小红书 / 抖音 / 视频号 / 知乎稿件 | 五维打分（100 分）+ 行级问题码 + Top 5 改法 + 备选标题/开头/结尾 + 改后复检 |
| B 选题预检 | 一行一个选题或标题候选 | 打分排序 + 保留 / 改写 / 毙掉判定 + 风险词定位 |
| C 发布复盘 | 阅读/完读/转发/涨粉等真实数据（CSV / JSON） | 漏斗归因 + 单变量下一轮动作清单 |

所有脚本使用 Python 标准库，零依赖、不联网、不上传数据。分数是诊断线索，不承诺流量结果。

## 安装

### 方式零：SkillHub 一键安装（已上架）

> 请根据 https://skillhub.cn/install/skillhub.md，安装 `@user_c4e173f3/viral-content-clinic`。

SkillHub 页面：https://skillhub.cn/skills/user_c4e173f3/viral-content-clinic

### 方式一：对话安装（推荐）

把本仓库链接发给 WorkBuddy，说：

> 安装这个技能：https://github.com/hblmclove-svg/viral-content-clinic

### 方式二：手动安装

将本仓库（或 Releases 里的 `viral-content-clinic.zip`）解压到技能目录：

- 用户级：`~/.workbuddy/skills/viral-content-clinic/`
- 项目级：`<项目>/.workbuddy/skills/viral-content-clinic/`

新开会话即可生效。

### 方式三：作为技能市场源

在技能设置中配置本仓库地址，自动同步更新。

## 触发示例

- 「这篇公众号稿子能爆吗，帮我审一下」
- 「给这 5 个标题打分，哪些该毙掉」
- 「这篇阅读量低、完读率 24%，帮我复盘一下」
- 「帮我给这篇稿子去 AI 味，顺手看看有没有违规词」

## 命令行直接调用

```bash
# 成稿质检
python3 scripts/audit_copy.py examples/sample_draft.md --platform wechat

# 选题预检（逐行输入候选）
printf '%s\n' '我把周报流程改成3步，每天少花40分钟' '关于内容创作的全面深度解析' \
  | python3 scripts/audit_copy.py - --mode precheck --platform wechat

# 发布复盘
python3 scripts/review_performance.py examples/sample_metrics.csv
```

加 `--format json` 可输出结构化结果，便于二次处理。

## 目录结构

```
viral-content-clinic/
├── SKILL.md                        # 技能入口与工作流
├── scripts/
│   ├── audit_copy.py               # 成稿质检 / 选题预检
│   └── review_performance.py       # 发布数据漏斗归因
├── references/
│   ├── platform-playbooks.md       # 平台范式、标题公式、合规红线
│   └── rewrite-patterns.md         # 问题码 → 改法对照表
├── assets/
│   ├── report-template.md          # 体检报告模板
│   └── sample_metrics.csv          # 复盘数据示例
└── examples/
    ├── sample_draft.md             # 质检样例（可直接跑）
    └── sample_metrics.csv          # 复盘样例（可直接跑）
```

## 与同类技能的边界

- 不代写整篇原创稿，不做账号定位、全平台选题库搭建 —— 这些交给生成型技能。
- 不抓取平台后台数据，只分析用户提供的稿件或导出数据。
- 不编造平台算法权重或爆款案例；复盘阈值是经验诊断线，不是官方标准。

## 发布到技能市场

1. 本仓库顶层即含 `SKILL.md`，推送到 GitHub 后即为可安装技能；建议打一个 `v1.0.0` tag 并在 Releases 附上 `viral-content-clinic.zip`。
2. 官方技能市场：在 WorkBuddy 客户端内找「创建 / 发布技能」入口提交，安装时会自动做安全扫描。
3. 第三方目录收录：可按目录站要求提交仓库链接、一句话简介与适用场景。

## 许可

MIT，见 [LICENSE.md](LICENSE.md)。
