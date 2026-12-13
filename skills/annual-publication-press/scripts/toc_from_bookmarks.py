#!/usr/bin/env python3
"""從 PDF 書籤產生目錄草稿並核對頁碼。

只讀原檔。需要 pypdf：python -m pip install pypdf
"""

import argparse
import sys


def walk(items, reader, depth=1, rows=None, warn=None):
    if rows is None:
        rows = []
        warn = []
    for item in items:
        if isinstance(item, list):
            walk(item, reader, depth + 1, rows, warn)
            continue
        title = str(getattr(item, "title", "")).strip() or "（無標題）"
        try:
            idx = reader.get_destination_page_number(item)
        except Exception:
            idx = None
            warn.append(f"「{title}」沒有有效頁碼目標")
        rows.append({"level": depth, "title": title, "pdf_page": None if idx is None else idx + 1})
    return rows, warn


def show(page):
    return "—" if page is None else str(page)


def main() -> int:
    ap = argparse.ArgumentParser(description="由 PDF 書籤產生目錄並核對頁碼")
    ap.add_argument("pdf")
    ap.add_argument("--offset", type=int, default=0,
                    help="印刷頁碼 = PDF 頁序 + offset。例：內文第 1 頁在 PDF 第 9 頁，offset = -8")
    ap.add_argument("--max-level", type=int, default=3, help="超過此層級視為過深，預設 3")
    ap.add_argument("--markdown", action="store_true", help="輸出 Markdown 表格，可直接貼進刊物")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    try:
        from pypdf import PdfReader
    except ImportError:
        print("缺少 pypdf，請先執行：python -m pip install pypdf", file=sys.stderr)
        return 2

    try:
        reader = PdfReader(args.pdf, strict=False)
    except Exception as e:
        print(f"無法讀取 PDF：{e}", file=sys.stderr)
        return 2

    rows, warn = walk(reader.outline, reader)

    if not rows:
        print("此 PDF 沒有書籤。電子版將無法建立可點擊目錄。", file=sys.stderr)
        return 1

    for r in rows:
        r["print_page"] = None if r["pdf_page"] is None else r["pdf_page"] + args.offset

    max_depth = max(r["level"] for r in rows)
    if max_depth > args.max_level:
        warn.append(f"書籤最深 {max_depth} 層，超過建議的 {args.max_level} 層，閱讀時不易定位")

    prev = 0
    jumps = []
    for r in rows:
        p = r["print_page"]
        if p is None:
            continue
        if p < prev:
            jumps.append(f"{r['title']}（{p}）")
        prev = p
    if jumps:
        warn.append("頁碼未遞增，可能目錄順序或 offset 有誤：" + "、".join(jumps[:5]))

    bad = [f"{r['title']}（{r['print_page']}）" for r in rows
           if r["print_page"] is not None and r["print_page"] <= 0]
    if bad:
        warn.append("換算後頁碼為 0 或負值，請確認 --offset：" + "、".join(bad[:5]))

    if args.json:
        import json
        print(json.dumps({"entries": rows, "warnings": warn}, ensure_ascii=False, indent=2))
        return 0

    if args.markdown:
        print("| 層級 | 標題 | 頁碼 |")
        print("|---|---|---|")
        for r in rows:
            print(f"| {r['level']} | {'　' * (r['level'] - 1)}{r['title']} | {show(r['print_page'])} |")
    else:
        for r in rows:
            indent = "  " * (r["level"] - 1)
            print(f"{indent}{r['title']}  …… {show(r['print_page'])}")

    print(f"\n共 {len(rows)} 條，最深 {max_depth} 層。")
    for w in warn:
        print(f"[WARN] {w}")
    return 0


if __name__ == "__main__":
    sys.exit(main())