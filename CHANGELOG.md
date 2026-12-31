# Changelog

本项目的重要变更记录在此。格式参考 Keep a Changelog，版本号遵循语义化版本。

## [0.2.0] - 2026-12-31

### Added

- `paper-card`：把论文转成八栏精读卡（Markdown）与数字出处回查表（JSON），带数字回查、局限分标注与追问检查的校验脚本；
- `repo-onboarding-map`：把代码仓库转成七栏上手地图与 facts.json 事实包，附带 `analyze_repo.py` 事实采集与 `validate_repo_map.py` 回查校验；
- GitHub Actions `validate` 工作流：编译脚本，运行 paper-card 示例（含 claims 回查）、repo-onboarding-map 示例校验与分析器冒烟测试。

### Changed

- README 收录三个 Skill，安装命令改为同时安装三个目录，补充显式调用与自然语言调用示例；
- paper-card 与 repo-onboarding-map 采用纯文本 + 事实包交付，产物可回查、可被下一个 Agent 消费；
- 三个 Skill 统一移入 `skills/` 目录，以适配 `npx skills add rushgit/flower-skill` 与 npm 包分发；
- 新增 `package.json`（`flower-skill`，`agent-skill` 关键词）与 `skills.sh.json` 分组配置；

## [0.1.0] - 2026-07-20

### Added

- `distill-one-pager`：将长文、政策与方法论提炼为一页纸 Markdown 和横版信息图，附校验与渲染脚本。
