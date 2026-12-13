#!/usr/bin/env python3
"""刊物 PDF 印前預檢：頁數、尺寸、出血框、字體嵌入、影像色彩空間、書籤。

只讀原檔，不修改。需要 pypdf：python -m pip install pypdf
"""

import argparse
import sys
from collections import Counter

PT2MM = 25.4 / 72.0
OK, WARN, FAIL = "PASS", "WARN", "FAIL"


def mm(pt: float) -> float:
    return round(pt * PT2MM, 1)


def box(page, key):
    try:
        obj = page.get(key)
        return None if obj is None else obj.get_object()
    except Exception:
        return None


def collect_fonts(page, found: dict):
    try:
        res = page.get("/Resources")
        if res is None:
            return
        res = res.get_object()
        fonts = res.get("/Font")
        if fonts is None:
            return
        fonts = fonts.get_object()
        for _, ref in fonts.items():
            font = ref.get_object()
            subtype = str(font.get("/Subtype", ""))
            base = str(font.get("/BaseFont", "unknown")).lstrip("/")
            targets = [font]
            if subtype == "/Type0":
                desc = font.get("/DescendantFonts")
                if desc is not None:
                    targets = [d.get_object() for d in desc.get_object()]
            embedded = False
            for t in targets:
                fd = t.get("/FontDescriptor")
                if fd is None:
                    continue
                fd = fd.get_object()
                if any(k in fd for k in ("/FontFile", "/FontFile2", "/FontFile3")):
                    embedded = True
                    break
            key = (base, subtype)
            prev = found.get(key, True)
            found[key] = prev and (embedded or subtype == "/Type3")
    except Exception:
        return


def collect_images(page, found: dict, listing: list, page_no: int):
    try:
        res = page.get("/Resources")
        if res is None:
            return
        xo = res.get_object().get("/XObject")
        if xo is None:
            return
        for name, ref in xo.get_object().items():
            obj = ref.get_object()
            if str(obj.get("/Subtype", "")) != "/Image":
                continue
            cs_short = "unknown"
            cs_obj = obj.get("/ColorSpace")
            if cs_obj is not None:
                try:
                    cs_obj = cs_obj.get_object()
                except Exception:
                    pass
                if isinstance(cs_obj, list) and cs_obj:
                    cs_obj = cs_obj[0]
                try:
                    cs_name = str(cs_obj)
                except Exception:
                    cs_name = "unknown"
                cs_short = cs_name.replace("/Device", "").replace("/", "") or "unknown"
                if cs_name == "/ICCBased" and isinstance(cs_obj, list):
                    cs_short = "ICCBased"
            found[cs_short] += 1
            listing.append({
                "page": page_no,
                "name": str(name),
                "width": int(obj.get("/Width", 0)),
                "height": int(obj.get("/Height", 0)),
                "colorspace": cs_short,
                "filter": str(obj.get("/Filter", "")),
            })
    except Exception:
        return


def flatten_outline(items, depth=1, out=None):
    if out is None:
        out = []
    for item in items:
        if isinstance(item, list):
            flatten_outline(item, depth + 1, out)
        else:
            out.append((depth, str(getattr(item, "title", ""))))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="刊物 PDF 印前預檢")
    ap.add_argument("pdf", help="待檢查的 PDF 路徑")
    ap.add_argument("--bleed", type=float, default=3.0, help="要求出血 mm，預設 3")
    ap.add_argument("--trim", help="預期完成尺寸 mm，例如 210x297")
    ap.add_argument("--target", choices=["print", "digital"], default="print",
                    help="print 會把未嵌入字體與 RGB 影像判為 FAIL")
    ap.add_argument("--list-images", action="store_true", help="列出所有影像細節")
    ap.add_argument("--json", action="store_true", help="以 JSON 輸出")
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

    checks = []

    def add(item, status, detail):
        checks.append({"item": item, "status": status, "detail": detail})

    n = len(reader.pages)
    add("頁數", OK if n > 0 else FAIL, f"{n} 頁")
    add("頁數為 4 的倍數", OK if n % 4 == 0 else WARN,
        "符合裝訂台數基本要求" if n % 4 == 0 else f"{n} 頁無法整除 4，需補頁或改台數")

    if reader.is_encrypted:
        add("加密", FAIL, "檔案已加密（或受權限控管），多數印廠 RIP 會拒收")
    else:
        add("加密", OK, "未加密")

    try:
        add("PDF 版本", OK, f"{reader.pdf_header}")
    except Exception:
        pass

    sizes = Counter()
    for page in reader.pages:
        try:
            sizes[(round(page.mediabox.width), round(page.mediabox.height))] += 1
        except Exception:
            sizes[(0, 0)] += 1
    if len(sizes) == 1:
        (w, h), _ = sizes.most_common(1)[0]
        add("頁面尺寸", OK, f"全部一致：{mm(w)} × {mm(h)} mm")
    else:
        desc = "、".join(f"{mm(w)}×{mm(h)}mm ×{c} 頁" for (w, h), c in sizes.most_common())
        add("頁面尺寸", FAIL, f"不一致，共 {len(sizes)} 種：{desc}")

    if args.trim:
        try:
            tw, th = [float(x) for x in args.trim.lower().replace("×", "x").split("x")]
            (w, h), _ = sizes.most_common(1)[0]
            mw, mh = mm(w), mm(h)
            ok = abs(mw - (tw + args.bleed * 2)) <= 1.5 and abs(mh - (th + args.bleed * 2)) <= 1.5
            add("尺寸符合規格（含出血）", OK if ok else WARN,
                f"預期 {tw + args.bleed * 2:.0f}×{th + args.bleed * 2:.0f}mm，實得 {mw}×{mh}mm")
        except Exception:
            add("尺寸符合規格", WARN, "無法解析 --trim 參數")

    bleeds = Counter()
    for page in reader.pages:
        tb = box(page, "/TrimBox")
        mb = page.mediabox
        if tb is None:
            bleeds["缺 TrimBox"] += 1
        else:
            try:
                trim_w = float(tb[2]) - float(tb[0])
                bleeds[round((float(mb.width) - trim_w) / 2 * PT2MM, 1)] += 1
            except Exception:
                bleeds["無法解析"] += 1
    if "缺 TrimBox" in bleeds:
        add("出血框", WARN,
            f"{bleeds['缺 TrimBox']} 頁未設定 TrimBox，無法自動判斷出血；請確認輸出時已含 {args.bleed}mm 出血")
    else:
        vals = [k for k in bleeds]
        good = all(abs(v - args.bleed) <= 0.5 for v in vals)
        add("出血框", OK if good else FAIL,
            f"出血 {vals} mm（要求 {args.bleed}mm）")

    fonts = {}
    for page in reader.pages:
        collect_fonts(page, fonts)
    standard14 = {"Helvetica", "Helvetica-Bold", "Times-Roman", "Times-Bold",
                  "Times-Italic", "Courier", "Symbol", "ZapfDingbats", "Arial",
                  "ArialMT", "TimesNewRomanPSMT"}
    unembedded = [f"{name} {sub}" for (name, sub), emb in fonts.items() if not emb]
    base14_only = bool(unembedded) and all(
        f.split(" ")[0].split("+")[-1] in standard14 for f in unembedded)
    if not fonts:
        add("字體嵌入", WARN, "未偵測到字體資源（純圖檔或無法解析）")
    elif unembedded:
        note = "（含系統標準字體，印刷端字型可能被替代）" if base14_only else ""
        add("字體嵌入", FAIL if args.target == "print" else WARN,
            f"{len(unembedded)} 個字體未嵌入{note}：" + "、".join(unembedded[:8]) +
            ("…" if len(unembedded) > 8 else ""))
    else:
        add("字體嵌入", OK, f"{len(fonts)} 個字體全部嵌入")

    cs_count = Counter()
    images = []
    for i, page in enumerate(reader.pages, start=1):
        collect_images(page, cs_count, images, i)
    if not images:
        add("影像", OK, "未偵測到點陣影像")
    elif args.target == "print":
        rgb = cs_count.get("RGB", 0)
        add("影像色彩空間", OK if rgb == 0 else FAIL,
            f"共 {len(images)} 張；" + "、".join(f"{k}×{v}" for k, v in cs_count.most_common()))
    else:
        cmyk = cs_count.get("CMYK", 0)
        add("影像色彩空間", OK if cmyk == 0 else WARN,
            f"共 {len(images)} 張；" + "、".join(f"{k}×{v}" for k, v in cs_count.most_common()) +
            ("（電子版建議使用 RGB／sRGB）" if cmyk else ""))
        low = [im for im in images if min(im["width"], im["height"]) < 300]
        if low:
            add("影像像素量", WARN,
                f"{len(low)} 張影像長邊不足 300px，印刷幾乎確定不足解析度")

    try:
        outline = flatten_outline(reader.outline)
        if not outline:
            add("書籤／目錄", WARN, "無書籤，電子版將無法建立可點擊目錄")
        else:
            add("書籤／目錄", OK, f"{len(outline)} 個書籤項目")
    except Exception:
        add("書籤／目錄", WARN, "無法讀取書籤結構")

    fails = [c for c in checks if c["status"] == FAIL]
    warns = [c for c in checks if c["status"] == WARN]

    if args.json:
        import json
        print(json.dumps({"file": args.pdf, "checks": checks,
                          "images": images if args.list_images else [],
                          "summary": {"fail": len(fails), "warn": len(warns)}},
                         ensure_ascii=False, indent=2))
    else:
        width = max(len(c["item"]) for c in checks)
        print(f"預檢報告：{args.pdf}\n" + "-" * 60)
        for c in checks:
            print(f"[{c['status']}] {c['item'].ljust(width)}  {c['detail']}")
        print("-" * 60)
        print(f"結果：{len(fails)} 項 FAIL、{len(warns)} 項 WARN")
        label = "送印" if args.target == "print" else "上線"
        if fails:
            print(f"結論：不得{label}，請先修正上述 FAIL 項目。")
        elif warns:
            print(f"結論：可{label}，但須逐項確認 WARN 並留存判斷理由。")
        else:
            print("結論：全部通過。")
        if args.list_images and images:
            print("\n影像清單（頁/名稱/像素/色彩空間）：")
            for im in images:
                print(f"  p{im['page']:<4} {im['name']:<12} {im['width']}×{im['height']}  {im['colorspace']}")

    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())