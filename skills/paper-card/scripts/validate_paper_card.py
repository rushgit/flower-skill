#!/usr/bin/env python3
"""Paper Card 校验脚本。

用法：
    python3 validate_paper_card.py <card.md> --source <原文.txt> --claims <slug>.claims.json

硬门禁：
  1. 八栏齐全、顺序正确、无空栏；
  2. 各栏不超过字数上限；
  3. 受检栏中的每个数字都能在原文文本中回查；
  4. 局限与边界同时含【作者自述】与【读者判断】；
  5. 三点追问不含空话句式；
  6. 卡头含 sha256、年份与来源链接/路径；
  7. 事实回查表存在、条目字段完整，数字可在原文回查，且覆盖「主要结果」全部数字。

本 Skill 不产出图片，校验器也不接受任何图片参数。
只用标准库，离线可跑。退出码 0 = 通过，1 = 未通过。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

SECTIONS = ["一句话", "问题与动机", "方法", "数据与实验", "主要结果", "局限与边界", "可复现性", "三点追问"]
LIMITS = {
    "一句话": 60,
    "问题与动机": 220,
    "方法": 220,
    "数据与实验": 220,
    "主要结果": 300,
    "局限与边界": 220,
    "可复现性": 220,
    "三点追问": 220,
}
NUMBER_CHECKED = {"一句话", "问题与动机", "方法", "数据与实验", "主要结果", "可复现性"}
BANNED_PHRASES = ["可以进一步研究", "未来工作", "值得探索", "有待验证", "值得进一步"]
CLAIM_FIELDS = ("value", "where", "used_in")

NUM_RE = re.compile(r"(?<![A-Za-z0-9_.])\d+(?:\.\d+)?")
FW_DIGITS = str.maketrans("０１２３４５６７８９％．", "0123456789%.")
FW_COMMA = "\uff0c"
COMMA_SENTINEL = "\u0001"


def nfkc(s: str) -> str:
    return unicodedata.normalize("NFKC", s).translate(FW_DIGITS)


def normalize(text: str) -> str:
    """去千分位、全角转半角，用于数字回查。

    全角逗号必须先保护：NFKC 会把它变成半角逗号，若与真实千分位逗号
    混在一起处理，"V100，25%" 会被误合并成 "V10025"，导致 25 查不到。
    """
    text = text.replace(FW_COMMA, COMMA_SENTINEL)
    text = nfkc(text)
    text = re.sub(r"(?<=\d),(?=\d)", "", text)
    return text.replace(COMMA_SENTINEL, ",")


def number_tokens(text: str) -> set[str]:
    return set(NUM_RE.findall(normalize(text)))


def strip_list_markers(text: str) -> str:
    return "\n".join(re.sub(r"^\s*\d+[.)]\s*", "", ln) for ln in text.splitlines())


def parse_card(md: str) -> tuple[str, dict[str, str], list[str]]:
    lines = md.splitlines()
    header_lines: list[str] = []
    sections: dict[str, str] = {}
    order: list[str] = []
    current: str | None = None
    buf: list[str] = []
    for ln in lines:
        m = re.match(r"^##\s+(.+?)\s*$", ln)
        if m:
            if current is not None:
                sections[current] = "\n".join(buf).strip()
            title = re.sub(r"^[0-9]+[.、)）]?\s*", "", m.group(1)).strip().rstrip("：:")
            current = title
            order.append(title)
            buf = []
        elif current is None:
            header_lines.append(ln)
        else:
            buf.append(ln)
    if current is not None:
        sections[current] = "\n".join(buf).strip()
    return "\n".join(header_lines), sections, order


def char_count(text: str) -> int:
    return len(re.sub(r"\s+", "", text))


def check_claims(path: Path, sections: dict[str, str], src_tokens: set[str] | None, header: str) -> list[str]:
    """回查表：把关键数字钉回原文位置，并覆盖「主要结果」的全部数字。"""
    errs: list[str] = []
    if not path.exists():
        return [f"事实回查表不存在：{path}"]
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError) as exc:
        return [f"事实回查表不是合法 JSON：{path}（{exc}）"]
    if not isinstance(data, dict):
        return ["事实回查表顶层必须是对象"]
    claims = data.get("claims")
    if not isinstance(claims, list) or not claims:
        return ["事实回查表 claims 为空：至少记录「主要结果」里的每个数字"]
    for field in ("schema", "paper", "source_sha256"):
        if not str(data.get(field, "")).strip():
            errs.append(f"事实回查表缺少顶层字段：{field}")
    m = re.search(r"sha256[^\n]*?([0-9a-f]{12})", header, re.I)
    if m and str(data.get("source_sha256", "")).strip() != m.group(1):
        errs.append(f"回查表 source_sha256 与卡头 sha256 不一致：{data.get('source_sha256')!r} / {m.group(1)}")

    covered: set[str] = set()
    for i, claim in enumerate(claims, 1):
        if not isinstance(claim, dict):
            errs.append(f"回查表第 {i} 条不是对象")
            continue
        for field in CLAIM_FIELDS:
            if not str(claim.get(field, "")).strip():
                errs.append(f"回查表第 {i} 条缺少 {field}")
        used_in = str(claim.get("used_in", "")).strip()
        if used_in and used_in not in SECTIONS:
            errs.append(f"回查表第 {i} 条 used_in 不是约定栏目：{used_in}")
        where = str(claim.get("where", "")).strip()
        if "REPLACE" in where or where in {"待补", "未知", "?"}:
            errs.append(f"回查表第 {i} 条 where 是占位值：{where}")
        value = str(claim.get("value", ""))
        toks = number_tokens(value)
        covered |= toks
        if src_tokens is not None:
            for tok in toks:
                if tok not in src_tokens:
                    errs.append(f"回查表第 {i} 条：数字 {tok} 在原文中查不到")

    result_tokens = number_tokens(strip_list_markers(sections.get("主要结果", "")))
    missing = result_tokens - covered
    if missing:
        errs.append("「主要结果」的数字未在回查表中定位：" + "、".join(sorted(missing)))
    return errs


def validate(card_path: Path, source_path: Path | None, claims_path: Path | None) -> list[str]:
    errs: list[str] = []
    md = card_path.read_text(encoding="utf-8")
    header, sections, order = parse_card(md)

    if not re.search(r"sha256", header, re.I):
        errs.append("卡头缺少 sha256 前 12 位记录")
    if not re.search(r"(19|20)\d{2}", header):
        errs.append("卡头缺少年份")
    if not re.search(r"(https?://|arxiv|doi|\.pdf|/)", header, re.I):
        errs.append("卡头缺少原文链接或文件路径")

    missing = [s for s in SECTIONS if s not in sections]
    if missing:
        errs.append("缺少栏目：" + "、".join(missing))
    extra = [s for s in order if s not in SECTIONS]
    if extra:
        errs.append("出现非约定栏目：" + "、".join(extra))
    present = [s for s in order if s in SECTIONS]
    if present != [s for s in SECTIONS if s in sections]:
        errs.append("栏目顺序与约定不一致：" + " → ".join(present))

    for s in SECTIONS:
        body = sections.get(s, "")
        if not body:
            errs.append(f"栏目为空：{s}")
            continue
        n = char_count(body)
        if n > LIMITS[s]:
            errs.append(f"{s} 超字数上限：{n} > {LIMITS[s]}")

    lb = sections.get("局限与边界", "")
    for tag in ("【作者自述】", "【读者判断】"):
        if tag not in lb:
            errs.append(f"局限与边界缺少标注：{tag}")

    q = sections.get("三点追问", "")
    for phrase in BANNED_PHRASES:
        if phrase in q:
            errs.append(f"三点追问出现空话句式：“{phrase}”")

    src_tokens: set[str] | None = None
    if source_path is not None:
        if not source_path.exists():
            errs.append(f"原文不存在：{source_path}")
        else:
            src_tokens = number_tokens(source_path.read_text(encoding="utf-8", errors="ignore"))
            for s in SECTIONS:
                if s not in NUMBER_CHECKED or s not in sections:
                    continue
                body = strip_list_markers(sections[s])
                for tok in number_tokens(body):
                    if tok not in src_tokens:
                        errs.append(f"{s}：数字 {tok} 在原文中查不到")

    if claims_path is not None:
        errs.extend(check_claims(claims_path, sections, src_tokens, header))
    return errs


def main() -> int:
    ap = argparse.ArgumentParser(description="Paper Card 校验（纯文本交付）")
    ap.add_argument("card", type=Path)
    ap.add_argument("--source", type=Path, default=None, help="原文文本文件，用于数字回查")
    ap.add_argument("--claims", type=Path, required=True, help="事实回查表 JSON（正式交付物），校验数字出处")
    args = ap.parse_args()

    if not args.card.exists():
        print(f"FAIL：卡片不存在：{args.card}")
        return 1
    errs = validate(args.card, args.source, args.claims)
    if errs:
        print(f"FAIL：{args.card} 有 {len(errs)} 项未通过")
        for e in errs:
            print(f"  - {e}")
        return 1
    print(f"PASS：{args.card} 通过全部硬门禁（含事实回查表）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
