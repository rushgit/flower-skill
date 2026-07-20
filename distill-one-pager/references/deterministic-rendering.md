# 确定性排版后端

本后端负责真实字体、逐字准确和固定画布；当中文文字承担主要信息价值时，它可以直接成为首选，而不必先等待生成式图片失败。它也可以与 imagegen 生成的无文字视觉资产合成。

## 1. 启用条件

满足以下任一情况时使用：

- 用户明确要求 HTML、SVG、可编辑源文件、固定品牌规范或像素级控制；
- 日期、金额、条款、代码等不可错文字占据主要阅读价值；
- 图片必须承载大量不可缩写正文；
- `$imagegen` 不可用；
- 生成式整图出现汉字变形、伪字或关键数字错误。

不要因为已有模板或熟悉 CSS 就忽略视觉表现；也不要因为 imagegen 更灵活就让它承担高密度中文排版。

## 2. 选择工作模板

- `assets/templates/portrait-2x3.html`：2:3 竖版；
- `assets/templates/mobile-9x16.html`：9:16 手机竖版；
- `assets/templates/a4-portrait.html`：A4 竖版；
- `assets/templates/policy-analysis-2x3.html`：确实具有层级、参与方、工具、时序、闭环和影响链的政策分析起点；
- `assets/templates/onepager.css`：可复用排版原语。

模板只提供画布和技术起点。可重组网格、模块面积和视觉语言，不得把模板栏目当作内容要求。

## 3. 内容和排版

- 先从 Markdown 生成图片内容计划，再构建 HTML；
- 在 `#content-manifest` 中列出必须保留内容；
- 日期、金额、比例、电话和短代码使用 `.atomic` 或 `data-atomic`；
- 贯穿全页的稳定步骤编号使用连续的 `data-global-step`；
- 只对短标题、短标签和结论使用 `data-no-runt`，不对整页正文禁止换行；
- 面积服从信息量和重要性，不要求模块等高；
- 图标只在改善扫读时使用，并保持同一来源和视觉体系；
- 不复制参考案例的配色、勾叉、复选框或微观装饰。
- 最终文字不得使用 `scaleX()`、`scaleY()`、非等比矩阵变换或整图拉伸来适配空间；
- 混合后端中的 imagegen 资产不得含文字、数字、标识或伪文字，且只承担插画、纹理、图标或场景语义；
- 不把带文字的生成图当作底图再覆盖真实文字。

若一处裁切而另一处留白，先调整网格和内容表达，不全局缩小字号。标题、结论、日期和金额出现难看短尾时，优先改写或调整局部列宽。

## 4. 图标

若项目已安装 `@phosphor-icons/react` 与同级 `react`、`react-dom`，可从 Skill 根目录导出本页确实需要的图标：

```bash
node scripts/export_phosphor_icons.mjs \
  --package-dir <@phosphor-icons/react目录> \
  --output-dir <工作图标目录> \
  IconName...
```

导出器会复制 Phosphor 的 MIT 许可证。依赖不存在时，使用编号、文字和排版关系，不临时手画图标填空。

## 5. 渲染与自动验证

从 Skill 根目录运行，或把脚本路径解析为当前 `SKILL.md` 所在目录：

```bash
python3 scripts/render_onepager.py work.html output.png --profile portrait
python3 scripts/render_onepager.py work.html output.png --profile mobile
python3 scripts/render_onepager.py work.html output.png --profile a4
```

验证：

```bash
python3 scripts/validate_onepager.py \
  --markdown output.md \
  --html work.html \
  --image output.png \
  --profile <portrait|mobile|a4>
```

自动验证只能发现尺寸、溢出、字体、编号和内容清单等技术问题，不能代替人工视觉与事实检查。

模板诊断会检查实际文字元素及其祖先上的非等比或镜像变换；装饰图形的合法变换不会因此失败。若嵌入生成式资产，仍须实际打开图片确认其中没有残留伪文字。

## 6. 完成条件

- 目标画布原生排版且验证通过；
- 原图正文和缩略主链均可读；
- Markdown 与 PNG 通过统一 [quality-gates.md](quality-gates.md)；
- 只交付 Markdown 和 PNG，中间 HTML、图标和日志保留为工作文件或清理，不计入正式输出。
