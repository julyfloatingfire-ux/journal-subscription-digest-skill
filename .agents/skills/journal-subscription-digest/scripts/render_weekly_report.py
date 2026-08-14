#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any


SPACE = re.compile(r"\s+")
DOI_PREFIX = re.compile(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", re.I)


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def clean(value: Any) -> str:
    return SPACE.sub(" ", str(value or "")).strip()


def normalized_doi(value: Any) -> str:
    return DOI_PREFIX.sub("", clean(value)).casefold()


def normalized_title(value: Any) -> str:
    return re.sub(r"[^\w]+", "", clean(value).casefold(), flags=re.UNICODE)


def authors_text(value: Any) -> str:
    if isinstance(value, list):
        return ", ".join(clean(item) for item in value if clean(item)) or "作者未知"
    return clean(value) or "作者未知"


def display_title(record: dict[str, Any]) -> str:
    title = clean(record.get("title")) or "（题名缺失）"
    title_zh = clean(record.get("title_zh"))
    return f"{title}（{title_zh}）" if title_zh else title


def needs_chinese_title(title: str) -> bool:
    has_latin = any("a" <= char.casefold() <= "z" for char in title)
    has_cjk = any("\u3400" <= char <= "\u9fff" for char in title)
    return has_latin and not has_cjk


def match_directions(record: dict[str, Any], directions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    source_keywords = record.get("source_keywords") or []
    if not isinstance(source_keywords, list):
        source_keywords = []
    haystack = "\n".join(
        [clean(record.get("title")), clean(record.get("abstract"))]
        + [clean(item) for item in source_keywords]
    ).casefold()
    matched: list[dict[str, Any]] = []
    for direction in directions:
        excludes = [clean(word).casefold() for word in direction.get("exclude_keywords", [])]
        if any(word and word in haystack for word in excludes):
            continue
        keywords = [clean(word).casefold() for word in direction.get("keywords", [])]
        hits = sum(1 for word in dict.fromkeys(keywords) if word and word in haystack)
        if hits >= int(direction.get("minimum_keyword_hits", 1)):
            matched.append(direction)
    return matched


def article_block(record: dict[str, Any], journal: dict[str, Any], sequence: int) -> list[str]:
    title = display_title(record)
    doi = normalized_doi(record.get("doi"))
    url = clean(record.get("url")) or (f"https://doi.org/{doi}" if doi else "")
    linked_title = f"[{title}]({url})" if url else title
    lines = [
        f"### {sequence}. {linked_title}",
        "",
        f"**作者：** {authors_text(record.get('authors'))}　"
        f"**期刊：** {journal['title']}　"
        f"**发表日期：** {clean(record.get('published')) or '日期未知'}",
        "",
    ]
    abstract = clean(record.get("abstract"))
    summary = clean(record.get("gpt_summary"))
    if abstract:
        if record.get("abstract_complete") is False or record.get("abstract_may_be_truncated"):
            label = "来源摘要节选（数据源未提供完整摘要）"
        elif clean(record.get("language")).casefold().startswith("en") or "国外" in clean(journal.get("group")):
            label = "原文摘要"
        else:
            label = "来源摘要"
        lines.extend([f"**{label}：** {abstract}", ""])
    else:
        lines.extend(["**摘要状态：** 来源未提供摘要。", ""])
    if summary and abstract:
        lines.extend([f"**GPT 概述（据作者摘要生成）：** {summary}", ""])
    elif record.get("_matched") and not abstract:
        lines.extend(["**GPT 概述状态：** 无原始摘要，不生成内容性概述。", ""])
    return lines


def main() -> int:
    parser = argparse.ArgumentParser(description="Render a weekly digest from normalized records.")
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--journals", type=Path, required=True)
    parser.add_argument("--articles", type=Path, required=True)
    parser.add_argument("--start", required=True)
    parser.add_argument("--end", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--anomalies", type=Path, required=True)
    args = parser.parse_args()

    profile = load(args.profile)
    catalogue = load(args.journals)
    records = load(args.articles)
    if not isinstance(records, list):
        raise SystemExit("articles must be a JSON array")
    journals = {item["id"]: item for item in catalogue["journals"]}
    directions = profile["directions"]

    anomalies: list[str] = []
    deduplicated: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index, raw in enumerate(records):
        if not isinstance(raw, dict):
            anomalies.append(f"record[{index}]: invalid_record_type")
            continue
        title = clean(raw.get("title"))
        journal_id = clean(raw.get("journal_id"))
        if not title:
            anomalies.append(f"record[{index}]: missing_title")
            continue
        if journal_id not in journals:
            anomalies.append(f"{title}: unknown_journal_id={journal_id or '(empty)'}")
            continue
        if needs_chinese_title(title) and not clean(raw.get("title_zh")):
            anomalies.append(f"{title}: missing_chinese_title_translation")
        doi = normalized_doi(raw.get("doi"))
        key = f"doi:{doi}" if doi else f"title:{normalized_title(title)}|journal:{journal_id}"
        if key in seen:
            anomalies.append(f"{title}: duplicate_skipped")
            continue
        seen.add(key)
        raw["_matched"] = match_directions(raw, directions)
        if clean(raw.get("gpt_summary")) and not clean(raw.get("abstract")):
            anomalies.append(f"{title}: missing_source_text_for_summary; supplied_summary_omitted")
        elif any(d["summary_priority"] for d in raw["_matched"]) and not clean(raw.get("abstract")):
            anomalies.append(f"{title}: missing_source_text_for_summary")
        deduplicated.append(raw)

    # Research directions are also the reading-order sections. A record that
    # matches several directions is placed under the first configured one.
    # Reordering directions in the user-edited profile therefore changes the
    # report order without requiring code changes.
    sections: dict[str, list[dict[str, Any]]] = {item["id"]: [] for item in directions}
    other: list[dict[str, Any]] = []
    omitted_unmatched = 0
    for record in deduplicated:
        journal = journals[record["journal_id"]]
        if record["_matched"]:
            sections[record["_matched"][0]["id"]].append(record)
        elif journal["include_unmatched_as_title_only"]:
            other.append(record)
        else:
            omitted_unmatched += 1

    included_count = sum(len(items) for items in sections.values()) + len(other)
    lines = [
        f"# {profile['project_title']}：{args.start} 至 {args.end}",
        "",
        "## 本期概览",
        "",
        f"- 本期收录：{included_count}",
        f"- 未匹配且未收录：{omitted_unmatched}",
        "",
    ]
    sequence = 0
    for direction in directions:
        lines.extend([f"## {direction['title']}", ""])
        section_records = sections[direction["id"]]
        if not section_records:
            lines.extend(["本期无。", ""])
            continue
        for record in section_records:
            sequence += 1
            lines.extend(article_block(record, journals[record["journal_id"]], sequence))
    lines.extend(["## 其他论文", ""])
    if not other:
        lines.extend(["本期无。", ""])
    else:
        for record in other:
            sequence += 1
            lines.extend(article_block(record, journals[record["journal_id"]], sequence))
    lines.extend(["## 使用说明", "", "回复感兴趣论文的完整题名或 DOI，即可继续查询全文、做深度摘要，或在写入预演后选择性录入 Zotero。", ""])

    anomaly_lines = [f"# 异常清单：{args.start} 至 {args.end}", "", f"共 {len(anomalies)} 项。", ""]
    anomaly_lines.extend(f"- {item}" for item in anomalies)
    if not anomalies:
        anomaly_lines.append("- 无")
    anomaly_lines.append("")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.anomalies.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("\n".join(lines), encoding="utf-8")
    args.anomalies.write_text("\n".join(anomaly_lines), encoding="utf-8")
    print(f"report={args.output}")
    print(f"anomalies={args.anomalies}")
    print(f"included={included_count} omitted_unmatched={omitted_unmatched} anomalies_count={len(anomalies)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
