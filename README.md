# Flower Skills

English | [简体中文](./README.zh-CN.md)

[![validate](https://github.com/rushgit/flower-skill/actions/workflows/validate.yml/badge.svg)](https://github.com/rushgit/flower-skill/actions/workflows/validate.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](./LICENSE)

A growing collection of practical AI Skills I build and use at work, released as open source.

Each Skill ships a complete workflow, reference material, reusable templates and a validation script, so that a hard task is not merely "done" but done in a way that can be checked and handed to the next agent.

## Skills

| Skill | What it does | Input | Output |
| --- | --- | --- | --- |
| [`distill-one-pager`](./skills/distill-one-pager/) | Distills a long document into a one-page text brief and a dense infographic | URL, PDF, DOCX, Markdown, TXT or pasted text | One-page Markdown master copy + high-density PNG |
| [`paper-card`](./skills/paper-card/) | Reads a paper into an eight-section critical card with a citation ledger | Paper PDF, arXiv/DOI link or long text | Eight-section Markdown card + `claims.json` lookup table |
| [`repo-onboarding-map`](./skills/repo-onboarding-map/) | Turns a code repository into a verifiable onboarding map and a first-PR plan | Public GitHub URL or local repository path | Seven-section Markdown map + `facts.json` fact pack |

What separates the three is not the input but **what the reader is supposed to do afterwards**. `distill-one-pager` is for sharing: the downstream action is forwarding or presenting, so the PNG is the product. `paper-card` is for judging, and `repo-onboarding-map` is for acting: the downstream action is flipping back to the source, pasting a command or clicking a path, so their deliverables must be traceable, copyable and consumable by another agent — **neither of them produces images**. If a visual is explicitly requested, they emit a text layer (Markdown outline or Mermaid diagram) instead.

## distill-one-pager

`distill-one-pager` is for reading and forwarding complex material quickly. It does not merely shorten the text: it first separates facts, conclusions, conditions, risks and their logical links, then produces two deliverables that stay consistent with each other:

- `<topic>-one-page.md`: a structured, traceable one-page master copy;
- `<topic>-one-page.png`: a dense portrait infographic for scanning and sharing.

### Highlights

- **Two consistent deliverables**: Markdown and PNG versions carry the same numbers, dates, actors, conditions, conclusions and risks;
- **Content-driven layout**: picks a flow, decision chain, comparison matrix, hierarchy or a mix based on the material instead of stamping a fixed card template;
- **Boundaries preserved**: negations, exceptions, scope limits and risks survive compression;
- **Multiple portrait canvases**: 2:3, 9:16 and A4 portrait, laid out natively for their purpose;
- **Automated checks + visual review**: verifies size, overflow, key-content coverage and cross-version consistency.

### Reference example

Using "Methods of Work of Party Committees" (Selected Works of Mao Zedong, Vol. IV) as the source:

![Reference one-pager: Methods of Work of Party Committees](./skills/distill-one-pager/assets/examples/policy-analysis-reference.jpg)

## paper-card

`paper-card` turns a paper into an **eight-section critical card** plus a **fact ledger**. The reader's job is to decide whether to trust the paper and whether to reproduce it, and to jump back to the source when challenged — not to forward an image.

- `<slug>-paper-card.md`: the main deliverable — one-liner / problem & motivation / method / data & experiments / main results / limitations & boundaries / reproducibility / three follow-up questions;
- `<slug>.claims.json`: pins every key number and proper name to a page, section or figure, with `value` / `where` / `used_in`.

Hard constraint: every number in the card must be found in the source text, and every number in "main results" must have an entry in the ledger. "Limitations & boundaries" must separate 【author's own】 from 【reviewer's judgment】, and "three follow-up questions" must not contain filler such as "further research is needed". Validate with:

```bash
python3 skills/paper-card/scripts/validate_paper_card.py <card.md> --source <source.txt> --claims <slug>.claims.json
```

When the user explicitly wants slides, the "claim → evidence chain → weakest link + questions" chain can be written as a Markdown outline or Mermaid diagram; that is not the default deliverable, and no PNG is produced.

## repo-onboarding-map

`repo-onboarding-map` turns any code repository into a **seven-section onboarding map** and a **reusable fact pack**: one-liner positioning, module map, commands that actually run, entry points and data flow, recent hot spots, a 3–5 step first-PR plan and maintainer notes. It collects facts before writing, so paths, commands and change counts are never "plausible-looking".

```bash
# 1) Collect repository facts (facts.json is a deliverable, not just validator input)
python3 skills/repo-onboarding-map/scripts/analyze_repo.py <repo_path_or_url> --days 90 --json facts.json

# 2) Validate the map
python3 skills/repo-onboarding-map/scripts/validate_repo_map.py <repo>-onboarding-map.md --facts facts.json
```

Hard constraints: every path must exist; every command must prefix-match `facts.commands`; hot-spot change counts must equal the facts; when TODOs exist the plan must cite a real `path:line`. Demo: [`skills/repo-onboarding-map/examples/demo-repo-map.md`](./skills/repo-onboarding-map/examples/demo-repo-map.md). When the user explicitly wants a wiki/README snippet, a Mermaid topology may be embedded inside the "entry points and data flow" section; no PNG is produced.

## Install

### One command (recommended)

Install every Skill from this repository through the [skills.sh](https://skills.sh) CLI:

```bash
npx skills add rushgit/flower-skill
```

Install a single Skill, or target a specific agent:

```bash
npx skills add rushgit/flower-skill --skill paper-card -a codex
npx skills add rushgit/flower-skill --skill paper-card -a claude-code
```

### Try a Skill before installing

Every Skill ships a runnable example plus its validator, so you can check the "verifiable" claim in about a minute without calling any model:

```bash
python3 skills/paper-card/scripts/validate_paper_card.py skills/paper-card/examples/demo-paper-card.md --source skills/paper-card/examples/demo-source.txt --claims skills/paper-card/examples/demo-paper-card.claims.json
python3 skills/repo-onboarding-map/scripts/validate_repo_map.py skills/repo-onboarding-map/examples/demo-repo-map.md --facts skills/repo-onboarding-map/examples/demo-facts.json
```

Both print `PASS`. Edit a number in the demo card and the first one fails with the exact gate that caught it.

### Manual copy

All three Skills live under `skills/`. Clone or download this repository, then run the matching command from the repository root.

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

Restart the agent if the Skills do not show up immediately.

**Or just hand the repository link to** Claude Code / OpenCode / Codex.

## Usage

### Explicit invocation

Claude Code:

```text
/distill-one-pager turn this policy document into a one-page brief
/paper-card read this paper into an eight-section critical card
/repo-onboarding-map map this repository and find me a first PR to open
```

Codex / OpenCode:

```text
Use $distill-one-pager to turn this policy document into a one-page brief
Use $paper-card to read this paper into an eight-section critical card
Use $repo-onboarding-map to map this repository into a seven-section onboarding map
```

### Natural-language trigger

You can also describe the task directly; Codex can pick the Skill when the request matches its scope:

```text
Turn this long article into a one-page text brief and a shareable tall image.
```

To get a result that fits the purpose, state where possible:

- the material or link;
- the target reader;
- what the reader should do afterwards — understand a mechanism, compare options, or follow steps;
- the usage context — phone reading, social sharing or A4 printing;
- content that must be preserved or risks to watch.

## Feedback and contributing

Issues for usage problems, improvement ideas or new Skill candidates are welcome. Contribution workflow and local checks are in [CONTRIBUTING.md](./CONTRIBUTING.md). Before submitting, keep every Skill's instructions, references, scripts and examples self-contained, and avoid adding auxiliary documents unrelated to execution.
