# Flower Skills

简体中文 | [English](./README.md)

[![validate](https://github.com/rushgit/flower-skill/actions/workflows/validate.yml/badge.svg)](https://github.com/rushgit/flower-skill/actions/workflows/validate.yml)

一个持续整理、打磨并开源的实用 AI Skills 集合。

这个仓库收录我在实际工作中开发和使用的 Skill。每个 Skill 都尽量提供完整的工作流、参考资料、可复用模板与验证脚本，让复杂任务不只“能完成”，也能稳定地产出质量可靠的结果。



## Skills

| Skill | 用途 | 输入 | 输出 |
| --- | --- | --- | --- |
| [`distill-one-pager`](./skills/distill-one-pager/) | 将复杂长文提炼为一页纸文本和一张信息图 | URL、PDF、DOCX、Markdown、TXT 或长段文本 | 一页纸 Markdown 母稿 + 高密度 PNG |
| [`paper-card`](./skills/paper-card/) | 将论文精读为八栏精读卡与数字出处回查表 | 论文 PDF、arXiv/DOI 链接或长文本 | 八栏 Markdown 精读卡 + claims.json 回查表 |
| [`repo-onboarding-map`](./skills/repo-onboarding-map/) | 将代码仓库转成可核验的上手地图与首个 PR 路线 | 公开 GitHub URL 或本地仓库路径 | 七栏 Markdown 上手地图 + facts.json 事实包 |

后续新增的 Skill 会继续收录在这里。

三个 Skill 的分野不是输入不同，而是**读者看完之后要做什么**：`distill-one-pager` 是传播型，下游动作是转发与投屏，所以 PNG 就是产品；`paper-card` 是判读型，`repo-onboarding-map` 是执行型，下游动作是翻回原文、粘贴命令、点开路径，所以产物必须可回查、可复制、可被下一个 Agent 消费——**这两个不产出图片**。若确需展示，只提供 Markdown 大纲／Mermaid 拓扑这样的文本派生层。



## distill-one-pager

`distill-one-pager` 面向需要快速理解和传播复杂材料的场景。它不只是缩短原文，而是先梳理事实、结论、条件、风险与逻辑关系，再生成两个事实一致的交付物：

- `<主题>-one-page.md`：结构完整、可追溯的一页纸文本母稿；
- `<主题>-one-page.png`：适合浏览和分享的高密度竖版信息图。

### 主要特点

- **双交付物**：同时生成 Markdown 文字版和 PNG 图片版；
- **事实一致**：两个版本中的数字、日期、对象、条件、结论和风险保持一致；
- **内容驱动版式**：根据材料选择流程、判断链、对比矩阵、层级关系或混合布局，而不是机械套用固定卡片；
- **保留关键边界**：避免在压缩过程中丢失否定、例外、适用范围和风险；
- **多种竖版画布**：支持 2:3、9:16 和 A4 竖版，按用途原生排版；
- **自动检查 + 视觉复核**：检查尺寸、溢出、关键内容覆盖和两个版本的一致性。

### 质量参考示例

以《毛选》第4卷《党委会的工作方法》为例：

![《党委会的工作方法》一页纸质量参考示例](./skills/distill-one-pager/assets/examples/policy-analysis-reference.jpg)



## paper-card

`paper-card` 把一篇论文变成一份**八栏精读卡**和一份**事实回查表**。它服务的读者任务是：判断这篇论文该不该信、值不值得复现，被质疑时能立刻翻回原文，而不是转发一张图。

- `<slug>-paper-card.md`：八栏主交付 —— 一句话 / 问题与动机 / 方法 / 数据与实验 / 主要结果 / 局限与边界 / 可复现性 / 三点追问；
- `<slug>.claims.json`：把关键数字与专名钉回页码、小节、图表号，含 `value` / `where` / `used_in`。

关键约束：卡片里的每个数字必须能在原文文本中回查，「主要结果」的每个数字必须在回查表里有出处；`局限与边界` 必须分开标注【作者自述】与【读者判断】；`三点追问` 禁止"可以进一步研究"这类空话。校验：

```bash
python3 skills/paper-card/scripts/validate_paper_card.py <card.md> --source <原文.txt> --claims <slug>.claims.json
```

用户明确要投屏时，可把「主张带 → 证据链三列 → 最弱一环 + 三点追问」写成 Markdown 大纲或 Mermaid 流程图贴进幻灯片；这不是默认交付物，也不生成 PNG。

## repo-onboarding-map

`repo-onboarding-map` 把任意代码仓库变成一份**七栏上手地图**和一个**可二次消费的事实包**：一句话定位、模块地图、真实可跑的命令、入口与数据流、近期热点、3–5 步首个 PR 路线与维护者注记。它先采集事实再写作，避免"看起来合理"的路径、命令与改动次数。

```bash
# 1) 采集仓库事实（facts.json 是正式交付物，不只是校验器输入）
python3 skills/repo-onboarding-map/scripts/analyze_repo.py <仓库路径或URL> --days 90 --json facts.json

# 2) 校验地图
python3 skills/repo-onboarding-map/scripts/validate_repo_map.py <repo>-onboarding-map.md --facts facts.json
```

关键约束：所有路径必须真实存在；所有命令必须能从前缀匹配到 facts.commands；热点改动次数必须与 facts 一致；有 TODO 时必须引用真实的 `路径:行号`。自带示例：[`skills/repo-onboarding-map/examples/demo-repo-map.md`](./skills/repo-onboarding-map/examples/demo-repo-map.md)。用户明确要贴 wiki / README 时，可在「入口与数据流」栏内嵌 Mermaid 拓扑；不生成 PNG。

## 如何使用

### 一条命令安装（推荐）

通过 [skills.sh](https://skills.sh) 的 CLI 从本仓库安装全部 Skill：

```bash
npx skills add rushgit/flower-skill
```

只装某一个、或指定目标工具：

```bash
npx skills add rushgit/flower-skill --skill paper-card -a codex
npx skills add rushgit/flower-skill --skill paper-card -a claude-code
```

### 装之前先验一下

每个 Skill 都带一份可运行的示例和校验脚本，不调模型也能在一分钟内验证“可回查”这件事：

```bash
python3 skills/paper-card/scripts/validate_paper_card.py skills/paper-card/examples/demo-paper-card.md --source skills/paper-card/examples/demo-source.txt --claims skills/paper-card/examples/demo-paper-card.claims.json
python3 skills/repo-onboarding-map/scripts/validate_repo_map.py skills/repo-onboarding-map/examples/demo-repo-map.md --facts skills/repo-onboarding-map/examples/demo-facts.json
```

两条都会打印 `PASS`。把示例卡片里的某个数字改掉，第一条就会失败，并指出是哪道门禁拦下的。

### 手动拷贝

三个 Skill 都位于仓库的 `skills/` 目录下。克隆或下载本仓库后，在仓库根目录执行对应命令。

**Claude Code**

```bash
mkdir -p "$HOME/.claude/skills" && cp -R skills/distill-one-pager skills/paper-card skills/repo-onboarding-map "$HOME/.claude/skills/"
```

**OpenCode**

```bash
mkdir -p "$HOME/.config/opencode/skills" && cp -R skills/distill-one-pager skills/paper-card skills/repo-onboarding-map "$HOME/.config/opencode/skills/"
```

**Codex**

```bash
mkdir -p "$HOME/.agents/skills" && cp -R skills/distill-one-pager skills/paper-card skills/repo-onboarding-map "$HOME/.agents/skills/"
```

如果安装后没有立即出现，请重新启动对应工具。

**或者直接把项目链接丢给** Claude Code / OpenCode / Codex



## 使用

### 显式调用

Claude Code：

```text
/distill-one-pager 将这份政策文件提炼为一页明白纸
/paper-card 精读这篇论文并生成八栏精读卡
/repo-onboarding-map 帮我梳理这个仓库并找出第一个可提 PR 的着手点
```

Codex / OpenCode：

```text
使用 $distill-one-pager 将这份政策文件提炼为一页明白纸
使用 $paper-card 精读这篇论文并生成八栏精读卡
使用 $repo-onboarding-map 梳理这个仓库，输出七栏上手地图
```



### 自然语言触发

也可以直接描述任务。请求与 Skill 的适用范围匹配时，Codex 可以自动选择它：

```text
把这份长文整理成一页纸文字版和一张适合分享的长图。
```

为了得到更贴合用途的结果，建议尽量说明：

- 材料或链接；
- 目标读者；
- 希望读者看完后完成的任务，例如理解机制、比较选项或执行方法；
- 使用场景，例如手机阅读、社交媒体分享或 A4 打印；
- 必须保留的内容或特别关注的风险。



## 反馈与贡献

欢迎通过 Issue 反馈使用问题、提出改进建议，或分享适合沉淀为 Skill 的重复工作流；贡献流程与本地检查命令见 [CONTRIBUTING.md](./CONTRIBUTING.md)。提交改动前，请确保 Skill 的说明、参考资料、脚本和示例保持自包含，并避免加入与执行无关的辅助文档。
