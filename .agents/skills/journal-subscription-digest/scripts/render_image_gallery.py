#!/usr/bin/env python3
from __future__ import annotations

import argparse
import html
import json
import os
import shutil
import signal
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

from render_weekly_report import authors_text, clean, display_title, load, match_directions


WIDTH, HEIGHT = 1242, 1660
PALETTE = [
    ("#963C32", "#F1E1DB"),
    ("#896419", "#F2E9D3"),
    ("#17675F", "#DDEDE9"),
    ("#45586E", "#E1E7ED"),
]


def weight(record: dict[str, Any]) -> int:
    value = "".join(
        [display_title(record), clean(record.get("abstract")), clean(record.get("gpt_summary"))]
    )
    return sum(2 if "\u3400" <= char <= "\u9fff" else 1 for char in value) + 120


def ordered_records(
    records: list[dict[str, Any]], directions: list[dict[str, Any]], journals: dict[str, dict[str, Any]]
) -> list[tuple[str, int, dict[str, Any]]]:
    sections: dict[str, list[dict[str, Any]]] = {row["id"]: [] for row in directions}
    other: list[dict[str, Any]] = []
    for record in records:
        record["_matched"] = match_directions(record, directions)
        if record["_matched"]:
            sections[record["_matched"][0]["id"]].append(record)
        elif journals[record["journal_id"]].get("include_unmatched_as_title_only", False):
            other.append(record)
    result: list[tuple[str, int, dict[str, Any]]] = []
    sequence = 0
    for direction in directions:
        for record in sections[direction["id"]]:
            sequence += 1
            result.append((direction["title"], sequence, record))
    for record in other:
        sequence += 1
        result.append(("其他论文", sequence, record))
    return result


def group_cards(rows: list[tuple[str, int, dict[str, Any]]]) -> list[list[tuple[str, int, dict[str, Any]]]]:
    cards: list[list[tuple[str, int, dict[str, Any]]]] = []
    index = 0
    while index < len(rows):
        first = rows[index]
        card = [first]
        if index + 1 < len(rows):
            second = rows[index + 1]
            if (
                first[0] == second[0]
                and weight(first[2]) <= 800
                and weight(second[2]) <= 800
                and weight(first[2]) + weight(second[2]) <= 1350
            ):
                card.append(second)
        cards.append(card)
        index += len(card)
    return cards


def abstract_label(record: dict[str, Any], journal: dict[str, Any]) -> str:
    if record.get("abstract_complete") is False or record.get("abstract_may_be_truncated"):
        return "来源摘要节选 · 待补全"
    if clean(record.get("language")).casefold().startswith("en") or "国外" in clean(journal.get("group")):
        return "ORIGINAL ABSTRACT · 原文摘要"
    return "来源摘要"


def paper_html(sequence: int, record: dict[str, Any], journal: dict[str, Any], accent: str) -> str:
    title = html.escape(display_title(record))
    authors = html.escape(authors_text(record.get("authors")))
    journal_title = html.escape(clean(journal.get("title")) or "期刊未提供")
    published = html.escape(clean(record.get("published")) or "日期未提供")
    abstract = clean(record.get("abstract"))
    if abstract:
        abstract_block = (
            f'<div class="abstract-label">{html.escape(abstract_label(record, journal))}</div>'
            f'<div class="abstract">{html.escape(abstract)}</div>'
        )
    else:
        abstract_block = '<div class="missing">来源未提供摘要，不生成内容性概述。</div>'
    summary = clean(record.get("gpt_summary"))
    summary_block = ""
    if summary and abstract:
        summary_block = (
            '<div class="summary"><b>GPT 中文概要 · 据上述摘要生成</b>'
            f'<div>{html.escape(summary)}</div></div>'
        )
    return f"""
    <article class="paper" style="--accent:{accent}">
      <div class="number">{sequence:02d}</div>
      <div><h2>{title}</h2><div class="meta"><b>{authors}</b><span>{journal_title}</span><span>{published}</span></div>
      {abstract_block}{summary_block}</div>
    </article>"""


def page_html(
    title: str, date_range: str, page: int, total: int, card: list[tuple[str, int, dict[str, Any]]] | None,
    journals: dict[str, dict[str, Any]], article_count: int,
) -> str:
    if card:
        section = card[0][0]
        accent, tint = PALETTE[min((page - 2) % len(PALETTE), len(PALETTE) - 1)]
        body = "".join(paper_html(seq, record, journals[record["journal_id"]], accent) for _, seq, record in card)
        main_class = "content"
    else:
        section = "WEEKLY JOURNAL DIGEST"
        accent, tint = PALETTE[0]
        main_class = "cover"
        body = f"""<div class="kicker">WEEKLY JOURNAL DIGEST</div><h1>{html.escape(title)}</h1>
        <div class="cover-date">{html.escape(date_range)}</div><div class="rule"></div>
        <div class="stat"><strong>{article_count}</strong><span>篇论文·按研究方向编排</span></div>"""
    return f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><style>
*{{box-sizing:border-box}}html,body{{margin:0;width:{WIDTH}px;height:{HEIGHT}px;overflow:hidden}}body{{--body-size:27px;color:#20252b;background:#ece7df;font-family:"PingFang SC","Helvetica Neue",Arial,sans-serif}}
.card{{position:relative;width:{WIDTH}px;height:{HEIGHT}px;padding:74px 76px 58px;background:radial-gradient(circle at 92% 3%,{tint} 0,{tint} 12%,transparent 32%),linear-gradient(145deg,#fffefb,#f7f2ea);overflow:hidden}}.card:before{{content:"";position:absolute;left:0;top:0;width:18px;height:100%;background:{accent}}}
header{{height:80px;display:flex;justify-content:space-between;border-bottom:2px solid {accent};padding-bottom:22px}}.issue{{font-size:23px;font-weight:700;letter-spacing:.1em;color:{accent}}}.section{{font-family:"Songti SC",serif;font-size:27px;font-weight:700}}
.content{{height:1390px;padding-top:34px;overflow:hidden}}.paper{{display:grid;grid-template-columns:76px 1fr;gap:24px;padding:8px 0 32px}}.paper+.paper{{border-top:1px solid #c9c2b8;padding-top:34px}}.number{{width:66px;height:66px;border:2px solid var(--accent);color:var(--accent);display:grid;place-items:center;border-radius:50%;font-size:25px;font-weight:700}}
h2{{margin:0 0 17px;font-family:"Songti SC",serif;font-size:calc(var(--body-size)*1.27);line-height:1.34}}.meta{{display:flex;flex-wrap:wrap;gap:9px 20px;margin-bottom:20px;color:#5b6066;font-size:calc(var(--body-size)*.78)}}.meta span:before{{content:"·";color:var(--accent);margin-right:16px}}
.abstract-label,.summary b{{display:block;margin-bottom:9px;color:var(--accent);font-size:calc(var(--body-size)*.70);letter-spacing:.06em}}.abstract{{font-family:"Songti SC","Times New Roman",serif;font-size:var(--body-size);line-height:1.62;text-align:justify;overflow-wrap:anywhere}}.summary{{margin-top:18px;padding:17px 20px;border-left:5px solid var(--accent);background:#ffffff75;font-family:"Songti SC",serif;font-size:calc(var(--body-size)*.94);line-height:1.58}}.missing{{padding:20px;background:#eee8df}}
footer{{position:absolute;bottom:36px;left:76px;right:76px;display:flex;justify-content:space-between;color:#78736c;font-size:19px}}.cover{{padding:170px 28px}}.kicker{{color:{accent};font-size:24px;font-weight:800;letter-spacing:.2em}}.cover h1{{margin:46px 0 24px;font-family:"Songti SC",serif;font-size:82px;line-height:1.18}}.cover-date{{font-size:31px;color:#575a5e}}.rule{{width:180px;height:8px;margin:60px 0 54px;background:{accent}}}.stat{{display:flex;align-items:baseline;gap:24px}}.stat strong{{font-size:88px;font-weight:300;color:{accent}}}.stat span{{font-size:28px}}
</style></head><body><main class="card"><header><div class="issue">{html.escape(date_range)}</div><div class="section">{html.escape(section)}</div></header><section class="{main_class}">{body}</section><footer><span>{html.escape(title)}</span><span>{page:02d} / {total:02d}</span></footer></main>
<script>const b=document.querySelector('.content');if(b){{let s=27;while(b.scrollHeight>b.clientHeight&&s>20){{s--;document.body.style.setProperty('--body-size',s+'px')}}document.body.dataset.overflow=String(b.scrollHeight>b.clientHeight)}}</script></body></html>"""


def chrome_path(explicit: str) -> str:
    for value in [explicit, shutil.which("google-chrome") or "", shutil.which("chromium") or "", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Chromium.app/Contents/MacOS/Chromium"]:
        if value and Path(value).is_file():
            return value
    return ""


def render(browser: str, source: Path, target: Path, profile: str) -> None:
    target.unlink(missing_ok=True)
    process = subprocess.Popen([
        browser, "--headless=new", "--hide-scrollbars", "--disable-gpu", "--disable-extensions",
        "--disable-background-networking", "--no-first-run", "--no-default-browser-check",
        "--force-device-scale-factor=1", f"--window-size={WIDTH},{HEIGHT}", "--virtual-time-budget=1000",
        f"--user-data-dir={profile}", f"--screenshot={target}", source.resolve().as_uri(),
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    deadline = time.monotonic() + 12
    while time.monotonic() < deadline and not (target.is_file() and target.stat().st_size):
        if process.poll() is not None:
            break
        time.sleep(.1)
    if not (target.is_file() and target.stat().st_size):
        if process.poll() is None: os.killpg(process.pid, signal.SIGTERM)
        raise RuntimeError(f"渲染失败：{target.name}")
    time.sleep(.8)
    if process.poll() is None:
        os.killpg(process.pid, signal.SIGTERM)
        try: process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL); process.wait(timeout=2)


def main() -> int:
    parser = argparse.ArgumentParser(description="Render a portrait PNG gallery from normalized journal records.")
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--journals", type=Path, required=True)
    parser.add_argument("--articles", type=Path, required=True)
    parser.add_argument("--start", required=True); parser.add_argument("--end", required=True)
    parser.add_argument("--output", type=Path, required=True); parser.add_argument("--chrome", default="")
    parser.add_argument("--html-only", action="store_true")
    args = parser.parse_args()
    profile, catalogue, records = load(args.profile), load(args.journals), load(args.articles)
    journals = {row["id"]: row for row in catalogue["journals"]}
    rows = ordered_records(records, profile["directions"], journals)
    cards = group_cards(rows); total = len(cards) + 1
    html_dir, image_dir = args.output / "html", args.output / "images"
    html_dir.mkdir(parents=True, exist_ok=True); image_dir.mkdir(parents=True, exist_ok=True)
    pages: list[dict[str, Any]] = []
    for page, card in enumerate([None] + cards, start=1):
        name = "001-cover" if page == 1 else f"{page:03d}"
        source = html_dir / f"{name}.html"
        source.write_text(page_html(profile["project_title"], f"{args.start} — {args.end}", page, total, card, journals, len(rows)), encoding="utf-8")
        pages.append({"page": page, "html": str(source.relative_to(args.output)), "articles": [] if card is None else [seq for _, seq, _ in card]})
    browser = "" if args.html_only else chrome_path(args.chrome)
    if not args.html_only and not browser: raise SystemExit("未找到Chrome/Chromium；可使用--html-only。")
    if browser:
        with tempfile.TemporaryDirectory(prefix="journal-gallery-") as browser_profile:
            for row in pages:
                name = "001-cover" if row["page"] == 1 else f"{row['page']:03d}"
                target = image_dir / f"{name}.png"; render(browser, args.output / row["html"], target, browser_profile); row["image"] = str(target.relative_to(args.output))
    manifest = {"dimensions": {"width": WIDTH, "height": HEIGHT}, "article_count": len(rows), "page_count": total, "images_rendered": bool(browser), "pages": pages}
    (args.output / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(manifest | {"output": str(args.output)}, ensure_ascii=False, indent=2)); return 0


if __name__ == "__main__":
    raise SystemExit(main())
