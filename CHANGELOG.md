# Changelog

本项目的重要变更记录在此。格式参考 Keep a Changelog，版本号遵循语义化版本。

## [0.2.0] - 2026-12-31

### Added

- `paper-card`：把论文转成八栏精读卡（Markdown）和 2:3 组会一页图（PNG），带数字回查、局限分标注与追问检查的校验脚本；
- `repo-onboarding-map`：把代码仓库转成七栏上手地图、可选 2:3 架构图，附带 `analyze_repo.py` 事实采集与 `validate_repo_map.py` 回查校验；
- GitHub Actions `validate` 工作流：编译脚本并运行 paper-card、repo-onboarding-map 的示例校验。

### Changed

- README 收录三个 Skill，安装命令改为同时安装三个目录，补充显式调用与自然语言调用示例；
- 三个 Skill 的 `render_onepager.py` 增加 `--no-sandbox`，以适配受限环境下的 Headless Chrome。

## [0.1.0] - 2026-07-20

### Added

- `distill-one-pager`：将长文、政策与方法论提炼为一页纸 Markdown 和横版信息图，附校验与渲染脚本。
