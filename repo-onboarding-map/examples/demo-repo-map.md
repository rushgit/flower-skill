# 上手地图：flower-skill

- 仓库：https://github.com/rushgit/flower-skill
- commit：112e3e01e239
- 生成日期：2026-12-31
- License：MIT
- 主语言：Python

## 一句话

三个 AI Skill 的合集，把长文、论文和陌生仓库转成可校验的文本、事实包与一页纸交付物，面向用 Codex / Claude Code 的开发者。

## 模块地图

| 路径 | 职责 | 关键文件 |
| --- | --- | --- |
| `distill-one-pager` | 将长文、政策与方法论提炼为一页纸 Markdown 和竖版 PNG | `distill-one-pager/SKILL.md`、`distill-one-pager/scripts/validate_onepager.py` |
| `paper-card` | 将论文转成八栏精读卡与事实回查表 JSON | `paper-card/SKILL.md`、`paper-card/scripts/validate_paper_card.py` |
| `repo-onboarding-map` | 将代码仓库转成七栏上手地图与 3–5 步首个 PR 路线 | `repo-onboarding-map/SKILL.md`、`repo-onboarding-map/scripts/validate_repo_map.py` |

## 运行与测试

```bash
python3 repo-onboarding-map/scripts/analyze_repo.py <仓库路径或URL> --days 90 --json facts.json
python3 repo-onboarding-map/scripts/validate_repo_map.py <repo>-onboarding-map.md --facts facts.json
python3 paper-card/scripts/validate_paper_card.py <card.md> --source <原文.txt> --claims <slug>.claims.json
python3 distill-one-pager/scripts/validate_onepager.py
```

未检测到自动化测试命令，三个 skill 的硬门禁由各自 `validate_*.py` 承担。

## 入口与数据流

三个 skill 彼此独立、无共享构建。`repo-onboarding-map/scripts/analyze_repo.py` 先把仓库扫成 `facts.json`（正式交付物），再由 `validate_repo_map.py` 回查七栏地图；`paper-card/scripts/validate_paper_card.py` 把卡片数字逐项回查原文，并用 `<slug>.claims.json` 定位出处；`distill-one-pager/scripts/validate_onepager.py` 校验一页纸尺寸与溢出。只有 `distill-one-pager` 是传播型、产出位图；另外两个是纯文本与结构化数据交付，各自不带模板与渲染脚本。

## 最近热点

近 365 天共 4 次提交，改动最多的文件如下（近 90 天无提交）：

| 文件 | 改动次数 |
| --- | --- |
| `distill-one-pager/SKILL.md` | 3 |
| `distill-one-pager/references/quality-gates.md` | 3 |
| `distill-one-pager/agents/openai.yaml` | 2 |

## 新手首个 PR 路线

未检测到可认领的 TODO，以下路线以阅读、跑校验和补用例为主。

1. 读 `README.md` 与 `distill-one-pager/SKILL.md`，理解“事实母稿 + 回查表／事实包 + 校验脚本”的三段式交付。
2. 跑一遍“运行与测试”里的 `validate_repo_map.py` 与 `validate_paper_card.py` 示例，确认两条校验链都能 PASS。
3. 按 `repo-onboarding-map/references/quality-gates.md` 第 3 节，为路径或命令回查补一条反向用例并写明预期报错。
4. 对照 `paper-card/references/quality-gates.md` 检查改动，并同步更新 `README.md` 的 Skills 表格。

## 维护者注记

当前测试文件 0 个、CI 配置 0 个，三个校验脚本是唯一门禁；近 365 天只有 4 次提交，热点前 10 全部落在 `distill-one-pager`。TODO 为 0，且缺少 `CONTRIBUTING.md`，外部贡献者没有入口说明。【判断】先把校验脚本接进 CI、补贡献指南并做真实分发，比继续增加 skill 更能改善审核信号。
