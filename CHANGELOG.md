# Changelog

本项目的重要变更记录在此。格式参考 Keep a Changelog，版本号遵循语义化版本。

## [Unreleased]

### Added

- English `README.md` as the primary README, with the previous Chinese version kept at `README.zh-CN.md` and a language switcher in both;
- Repository homepage now points at the skills.sh listing, and `rushgit/rushgit` carries a profile README.

## [0.3.0] - 2026-12-31

### Added

- `package.json`（包名 `flower-skill`，`files: ["skills"]`，`agent-skill` 关键词）与 `skills.sh.json` 分组配置，支持 `npx skills add rushgit/flower-skill` 与 npm 包分发；
- CI 增加 `npm pack --dry-run`，确保发布内容始终只含 `skills/` 下的 Skill；
- `repo-onboarding-map` 示例刷新为迁移后的布局与新的事实包。

### Changed

- 三个 Skill 统一移入 `skills/` 目录（`skills/distill-one-pager`、`skills/paper-card`、`skills/repo-onboarding-map`），README、CONTRIBUTING 与校验命令同步更新；
- README「如何使用」改为先给一条 `npx skills add` 命令，再给按工具的手动拷贝方式；
- `analyze_repo.py` 采集文件时改用 git 视角（tracked + 未忽略的 untracked），被 `.gitignore` 排除的本地产物不再进入事实包；热点统计同样只算现存文件；
- 移除误入版本库的 `__pycache__/*.pyc`，`.gitignore` 加上 Python 缓存规则，`package.json` 的 `files` 用否定模式把它们挡在 npm 包外。

## [0.2.0] - 2026-12-31

### Added

- `paper-card`：把论文转成八栏精读卡（Markdown）与数字出处回查表（JSON），带数字回查、局限分标注与追问检查的校验脚本；
- `repo-onboarding-map`：把代码仓库转成七栏上手地图与 facts.json 事实包，附带 `analyze_repo.py` 事实采集与 `validate_repo_map.py` 回查校验；
- GitHub Actions `validate` 工作流：编译脚本，运行 paper-card 示例（含 claims 回查）、repo-onboarding-map 示例校验与分析器冒烟测试；
- `CHANGELOG.md`、`CONTRIBUTING.md` 与示例事实包。

### Changed

- paper-card 与 repo-onboarding-map 采用纯文本 + 事实包交付，产物可回查、可被下一个 Agent 消费；
- README 收录三个 Skill，补充显式调用与自然语言调用示例。

## [0.1.0] - 2026-07-20

### Added

- `distill-one-pager`：将长文、政策与方法论提炼为一页纸 Markdown 和竖版信息图，附校验与渲染脚本。
