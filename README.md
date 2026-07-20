# Flower Skills

一个持续整理、打磨并开源的实用 AI Skills 集合。

这个仓库收录我在实际工作中开发和使用的 Skill。每个 Skill 都尽量提供完整的工作流、参考资料、可复用模板与验证脚本，让复杂任务不只“能完成”，也能稳定地产出质量可靠的结果。



## Skills

| Skill | 用途 | 输入 | 输出 |
| --- | --- | --- | --- |
| [`distill-one-pager`](./distill-one-pager/) | 将复杂长文提炼为一页纸文本和一张信息图 | URL、PDF、DOCX、Markdown、TXT 或长段文本 | 一页纸 Markdown 母稿 + 高密度 PNG |

后续新增的 Skill 会继续收录在这里。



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

![《党委会的工作方法》一页纸质量参考示例](./distill-one-pager/assets/examples/policy-analysis-reference.jpg)



## 如何使用

克隆或下载本仓库后，在仓库根目录执行对应命令。

### Claude Code

```bash
mkdir -p "$HOME/.claude/skills" && cp -R distill-one-pager "$HOME/.claude/skills/"
```

### OpenCode

```bash
mkdir -p "$HOME/.config/opencode/skills" && cp -R distill-one-pager "$HOME/.config/opencode/skills/"
```

### Codex

```bash
mkdir -p "$HOME/.agents/skills" && cp -R distill-one-pager "$HOME/.agents/skills/"
```

如果安装后没有立即出现，请重新启动对应工具。

**或者直接把项目链接丢给** Claude Code / OpenCode / Codex



## 使用

### 显式调用

Claude Code：

```text
/distill-one-pager 将这份政策文件提炼为一页明白纸
```

Codex / OpenCode：

```text
使用 $distill-one-pager 将这份政策文件提炼为一页明白纸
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

欢迎通过 Issue 反馈使用问题、提出改进建议，或分享适合沉淀为 Skill 的重复工作流。提交改动前，请确保 Skill 的说明、参考资料、脚本和示例保持自包含，并避免加入与执行无关的辅助文档。
