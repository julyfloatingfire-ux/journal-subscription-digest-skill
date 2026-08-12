#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import defaultdict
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


def record_id(record: dict[str, Any]) -> str:
    doi = normalized_doi(record.get("doi"))
    material = doi or f"{normalized_title(record.get('title'))}|{record.get('journal_id', '')}"
    return hashlib.sha1(material.encode("utf-8")).hexdigest()[:10]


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


def article_line(record: dict[str, Any], journal: dict[str, Any], matched: list[dict[str, Any]], sequence: int) -> list[str]:
    title = display_title(record)
    doi = normalized_doi(record.get("doi"))
    url = clean(record.get("url")) or (f"https://doi.org/{doi}" if doi else "")
    linked_title = f"[{title}]({url})" if url else title
    labels = "、".join(item["title"] for item in matched) or "未匹配重点方向"
    lines = [f"{sequence}. **{linked_title}**", f"   - 作者：{authors_text(record.get('authors'))}", f"   - 期刊：{journal['title']}；日期：{clean(record.get('published')) or '未知'}；方向：{labels}", f"   - 记录 ID：`{record_id(record)}`"]
    summary = clean(record.get("gpt_summary"))
    if summary and clean(record.get("abstract")):
        lines.append(f"   - GPT 概述：{summary}")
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

    priority: dict[str, list[dict[str, Any]]] = defaultdict(list)
    title_only: dict[str, list[dict[str, Any]]] = defaultdict(list)
    omitted_unmatched = 0
    for record in deduplicated:
        journal = journals[record["journal_id"]]
        if any(item["summary_priority"] for item in record["_matched"]):
            priority[journal["group"]].append(record)
        elif journal["include_unmatched_as_title_only"]:
            title_only[journal["group"]].append(record)
        else:
            omitted_unmatched += 1

    lines = [f"# {profile['project_title']}：{args.start} 至 {args.end}", "", "## 本期概览", "", f"- 检索记录：{len(records)}", f"- 去重后记录：{len(deduplicated)}", f"- 重点记录：{sum(map(len, priority.values()))}", f"- 仅题录记录：{sum(map(len, title_only.values()))}", f"- 未匹配且未收录：{omitted_unmatched}", f"- 异常：{len(anomalies)}", ""]
    lines.extend(["## 重点论文", ""])
    if not priority:
        lines.extend(["本期未发现符合重点方向的记录。", ""])
    sequence = 0
    for group in sorted(priority):
        lines.extend([f"### {group}", ""])
        for record in priority[group]:
            sequence += 1
            lines.extend(article_line(record, journals[record["journal_id"]], record["_matched"], sequence))
        lines.append("")
    lines.extend(["## 其他期刊题录", ""])
    if not title_only:
        lines.extend(["本期无其他题录。", ""])
    for group in sorted(title_only):
        lines.extend([f"### {group}", ""])
        for record in title_only[group]:
            journal = journals[record["journal_id"]]
            title = display_title(record)
            doi = normalized_doi(record.get("doi"))
            url = clean(record.get("url")) or (f"https://doi.org/{doi}" if doi else "")
            display = f"[{title}]({url})" if url else title
            sequence += 1
            lines.append(f"{sequence}. {display} — {authors_text(record.get('authors'))}，{journal['title']}，{clean(record.get('published')) or '日期未知'}，ID `{record_id(record)}`")
        lines.append("")
    lines.extend(["## 使用说明", "", "回复感兴趣论文的记录 ID、DOI 或完整题名，即可继续查询全文、做深度摘要，或在写入预演后选择性录入 Zotero。", ""])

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
    print(f"priority={sum(map(len, priority.values()))} title_only={sum(map(len, title_only.values()))} anomalies_count={len(anomalies)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
