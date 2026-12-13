#!/usr/bin/env python3
"""刊物頁數、台數、書脊與封面展開尺寸計算。僅使用標準函式庫。"""

import argparse
import json
import math
import sys


def parse_size(value: str) -> tuple[float, float]:
    try:
        w, h = value.lower().replace("×", "x").split("x")
        return float(w), float(h)
    except Exception:
        raise argparse.ArgumentTypeError("尺寸格式應為 寬x高，例如 210x297")


def thickness_mm(args) -> float:
    if args.paper_thickness is not None:
        return args.paper_thickness
    if args.gsm is not None:
        bulk = args.bulk if args.bulk is not None else 1.0
        return args.gsm * bulk / 1000.0
    return 0.0


def main() -> int:
    p = argparse.ArgumentParser(description="刊物頁數／台數／書脊計算")
    p.add_argument("--trim", type=parse_size, help="完成尺寸（mm），例如 210x297")
    p.add_argument("--pages", type=int, help="內文頁數（不含封面）")
    p.add_argument("--signature", type=int, default=16, help="每台頁數，預設 16")
    p.add_argument("--binding", choices=["perfect", "saddle", "sewn", "wire"], default="perfect",
                   help="perfect=膠裝 saddle=騎馬釘 sewn=穿線膠裝 wire=線圈")
    p.add_argument("--paper-thickness", type=float, help="單張紙厚（mm）")
    p.add_argument("--gsm", type=float, help="紙張基重（g/m²）")
    p.add_argument("--bulk", type=float, help="蓬鬆係數，預設 1.0")
    p.add_argument("--bleed", type=float, default=3.0, help="出血（mm），預設 3")
    p.add_argument("--chars", type=int, help="總字數")
    p.add_argument("--chars-per-page", type=int, default=850, help="每頁可容納字數")
    p.add_argument("--pages-per-article", type=int, help="每篇文章平均頁數")
    p.add_argument("--json", action="store_true", help="以 JSON 輸出")
    args = p.parse_args()

    if args.pages is None and args.chars is None:
        p.error("至少需提供 --pages 或 --chars")

    rows = []
    result = {}

    pages = args.pages
    if pages is None:
        pages = math.ceil(args.chars / args.chars_per_page)
        rows.append(("由字數推估頁數", f"{args.chars:,} 字 ÷ {args.chars_per_page} 字/頁 = {pages} 頁"))
        result["pages_from_chars"] = pages

    if pages is not None:
        unit = 4 if args.binding == "saddle" else max(2, args.signature)
        padded = math.ceil(pages / unit) * unit
        rows.append(("頁數", f"{pages} 頁"))
        rows.append(("需補頁數", f"{padded - pages} 頁（補至 {unit} 的倍數）"))
        rows.append(("定稿頁數", f"{padded} 頁"))
        if args.binding in {"perfect", "sewn"}:
            rows.append(("台數（帖）", f"{padded // args.signature} 台 × {args.signature} 頁"
                         if padded % args.signature == 0
                         else f"{padded} 頁無法整除 {args.signature} 頁/台，需再調整"))
        result.update({"pages": pages, "pages_padded": padded, "signatures": padded // args.signature})

        if args.binding == "saddle":
            if padded > 64:
                rows.append(("警告", "騎馬釘超過 64 頁易掉頁、翻不平，建議改膠裝"))
        elif args.binding in {"perfect", "sewn"} and padded < 40:
            rows.append(("提醒", "膠裝頁數過少（<40 頁）書背過薄，書脊文字可能無法印製"))

        t = thickness_mm(args)
        if t <= 0:
            rows.append(("書脊", "無法計算：請提供 --paper-thickness 或 --gsm"))
        else:
            if args.binding in {"saddle", "wire"}:
                rows.append(("書脊", "此裝訂方式無書脊，封面為單張展開"))
                spine = 0.0
            else:
                spine = padded / 2 * t
                rows.append(("單張紙厚", f"{t:.3f} mm"))
                rows.append(("書脊寬度", f"{spine:.2f} mm（{padded} ÷ 2 × {t:.3f}）"))
            result["spine_mm"] = round(spine, 2)

            if args.trim:
                w, h = args.trim
                b = args.bleed
                cover_w = w * 2 + spine + b * 2
                cover_h = h + b * 2
                rows.append(("封面展開（含出血）", f"{cover_w:.1f} × {cover_h:.1f} mm"))
                rows.append(("封面完成尺寸", f"{w * 2 + spine:.1f} × {h:.1f} mm"))
                result.update({"cover_spread_mm": [round(cover_w, 1), round(cover_h, 1)]})

    if args.chars and args.chars_per_page:
        capacity = (pages or 0) * args.chars_per_page
        rows.append(("頁面文字容量", f"{capacity:,} 字（約 {capacity / 1000:.0f} 千字）"))
        if args.pages_per_article:
            rows.append(("可容納篇數", f"約 {max(1, pages // args.pages_per_article)} 篇"
                         f"（每篇 {args.pages_per_article} 頁）"))
        result["text_capacity"] = capacity

    if args.json:
        result["details"] = [{"item": k, "value": v} for k, v in rows]
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    width = max(len(k) for k, _ in rows)
    for k, v in rows:
        print(f"{k.ljust(width)}  {v}")
    return 0


if __name__ == "__main__":
    sys.exit(main())