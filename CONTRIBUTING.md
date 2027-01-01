# Contributing

欢迎提交 Issue 或 PR：报告使用问题、改进现有 Skill，或提出新的 Skill 方向。

## 新增或修改 Skill 的最低要求

每个 Skill 放在 `skills/` 下的独立目录中，并保持自包含：

- `SKILL.md`：YAML frontmatter（`name`、`description`）写明触发场景；正文以“如何完成任务”的方法为主，交付契约与格式放在次要位置；
- `agents/openai.yaml`：Codex / OpenAI 使用的显示名与默认提示词；
- `references/quality-gates.md`：可逐条核对的验收标准；
- `scripts/`：可重复运行的确定性脚本（采集、渲染或校验），只使用 Python 标准库，离线可跑；
- `examples/`：至少一组可运行示例，供 CI 校验。

## 本地检查

提交前在仓库根目录运行：

```bash
python3 -m py_compile skills/paper-card/scripts/*.py skills/repo-onboarding-map/scripts/*.py skills/distill-one-pager/scripts/*.py
python3 skills/paper-card/scripts/validate_paper_card.py skills/paper-card/examples/demo-paper-card.md --source skills/paper-card/examples/demo-source.txt --claims skills/paper-card/examples/demo-paper-card.claims.json
python3 skills/repo-onboarding-map/scripts/validate_repo_map.py skills/repo-onboarding-map/examples/demo-repo-map.md --facts skills/repo-onboarding-map/examples/demo-facts.json
python3 skills/distill-one-pager/scripts/validate_onepager.py --markdown skills/distill-one-pager/examples/demo-onepager.md --html skills/distill-one-pager/examples/demo-onepager.html --image skills/distill-one-pager/examples/demo-onepager.png --profile portrait
npm pack --dry-run
```

一页纸校验需要可用的 Chrome/Chromium（可通过环境变量 `ONEPAGER_BROWSER` 指定可执行文件路径）。CI 只校验已提交的静态 PNG，并启动无头浏览器检查 HTML；不会重新渲染或覆盖交付 PNG。

PR 描述里请写清：解决什么问题、改了哪些文件、上面命令的输出结果。

## 提交约定

- Commit message 用祈使句说明改动，例如 `paper-card: tighten evidence chain checks`；
- 一个 PR 只做一件事；新增 Skill 请同时更新 `README.md` 的 Skills 表格与 `CHANGELOG.md`；
- `README.md` 为英文主版本，`README.zh-CN.md` 为中文版，改安装步骤或表格时两边同步；
- 不要提交 `outputs/`、`runs/` 或 `.workbuddy/` 下的运行产物，也不要提交 `__pycache__/`。
