# 上手地图：flower-skill

- 仓库：https://github.com/rushgit/flower-skill
- commit：0f92b73e89c7
- 生成日期：2026-12-31
- License：MIT
- 主语言：Python

## 一句话

三个面向 Codex / Claude Code 的文本型 Skill 合集：把长文、论文与陌生仓库转成可回查的交付物。

## 模块地图

| 路径 | 职责 | 关键文件 |
| --- | --- | --- |
| `skills/distill-one-pager` | 把长文压成一页纸母稿并渲染竖版 PNG，是唯一出图的 Skill | `skills/distill-one-pager/SKILL.md`、`skills/distill-one-pager/scripts/render_onepager.py` |
| `skills/paper-card` | 把论文读成八栏精读卡与数字回查表，只交付文本 | `skills/paper-card/SKILL.md`、`skills/paper-card/scripts/validate_paper_card.py` |
| `skills/repo-onboarding-map` | 先采集事实包再写七栏上手地图，产物可被下一个 Agent 消费 | `skills/repo-onboarding-map/SKILL.md`、`skills/repo-onboarding-map/scripts/analyze_repo.py` |

## 运行与测试

```bash
python3 skills/repo-onboarding-map/scripts/analyze_repo.py <仓库路径或URL> --days 90 --json facts.json
python3 skills/repo-onboarding-map/scripts/validate_repo_map.py <repo>-onboarding-map.md --facts facts.json
npx skills add rushgit/flower-skill
```

仓库没有自动化测试（测试文件 0 个），三个 `validate_*.py` 是硬门禁；CI 配置 1 个，在每次 push 与 PR 上跑 demo 校验和 `npm pack` 干跑。

## 入口与数据流

三个 Skill 各自独立，没有共享运行时。`skills/repo-onboarding-map/scripts/analyze_repo.py` 是唯一带采集步骤的入口：先扫出 `facts.json`，再由 `validate_repo_map.py` 逐项回查地图；`skills/paper-card/scripts/validate_paper_card.py` 用回查表把卡片数字钉回原文与页码；`skills/distill-one-pager/scripts/render_onepager.py` 是唯一的出图链路，其余两个只交付 Markdown 与 JSON。

## 最近热点

近 365 天共 13 次提交，改动集中在根目录文档与分发配置，最近的动作是补英文 README 与首次运行自检：

| 文件 | 改动次数 |
| --- | --- |
| `README.md` | 6 |
| `CHANGELOG.md` | 5 |
| `CONTRIBUTING.md` | 5 |
| `README.zh-CN.md` | 2 |
| `package.json` | 2 |

## 新手首个 PR 路线

未检测到 TODO，下面从文档与校验链条入手，不编造待修缺陷。

1. 读 `README.md`（英文主版本，中文见 `README.zh-CN.md`）的 Install 一节和 `CONTRIBUTING.md`，弄清 `skills/` 布局与分发约定。
2. 照 `skills/repo-onboarding-map/references/quality-gates.md` 跑一遍示例校验，确认 `demo-repo-map.md` 与 `demo-facts.json` 能 PASS。
3. 给 `skills/repo-onboarding-map/scripts/validate_repo_map.py` 的某条硬门禁补一个反向用例，写进同一份 quality-gates 的“反例”清单并注明预期报错。
4. 用 `npx skills add rushgit/flower-skill` 实测一次安装，把目录或元数据上不顺的地方记成一条 issue。

## 维护者注记

44 个文件里 35 个在 `skills/` 下，仓库自身测试文件 0 个，CI 只有 1 个工作流（跑 demo 校验加 `npm pack` 干跑）。热点前三全是根目录文档，说明最近在补文档与分发入口而不是加 Skill。TODO 为 0，下一步的信号不在代码里，而在外部使用证据：安装量、issue 与 PR 评审。
