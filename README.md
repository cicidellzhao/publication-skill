# 刊物製作 Skill（月刊／季刊／年度期刊）

一份把「月刊、季刊、年度期刊、會刊、年鑑、紀念特刊等各類印刷級刊物」從立項到付印的流程，封裝成可重複執行工序的 AI Skill。適用於紙本、電子、雙軌三種交付型態。

## 這份 Skill 解決什麼

做刊物，錯誤幾乎都集中在同樣幾個地方：頁數沒湊成台數、圖片解析度不足、字體沒嵌入、目錄頁碼對不上、電子版檔案過重。月刊與季刊每期重演一次，年度期刊則因為間隔太久而每年重新踩坑。這份 Skill 把這些問題變成可檢查的關卡，而不是靠記憶與運氣。

內容包含七個階段（規格鎖定 → 編務 → 版型 → 編排 → 印前預檢 → 電子版轉製 → 打樣驗收 → 歸檔），以及三支可直接執行的腳本。

## 目錄結構

```
skills/annual-publication-press/
├── SKILL.md                     主流程與品質關卡
├── references/
│   ├── delivery-modes.md        紙本／電子／雙軌差異與轉製
│   ├── spec-sheet.md            規格表、開本、書脊公式、紙張裝訂
│   ├── layout-system.md         網格、字級、中西文混排、頁面元素
│   ├── editorial-planning.md    欄目配額、截稿節奏、三校制、稿約
│   ├── preflight-checklist.md   印前檢查六大類逐條清單
│   ├── vendor-and-proofing.md   詢價、打樣、看印、到貨驗收
│   └── failure-modes.md         16 種常見失敗與預防
├── scripts/
│   ├── page_math.py             頁數、台數、書脊、封面展開、字數換算
│   ├── preflight_pdf.py         PDF 預檢（出血、字體嵌入、色彩空間、書籤）
│   └── toc_from_bookmarks.py    由書籤產生目錄並核對頁碼
└── assets/
    ├── a4-bleed-grid.svg        A4 出血版型母版（3mm 出血、12 欄）
    └── spec-sheet-template.csv  規格表模板
```

## 安裝

把 `skills/annual-publication-press/` 整個資料夾放進你的 Skill 目錄（例如 `workspace/.user_skills/`），重新載入後即可使用。

腳本依賴 Python 3.9 以上：`preflight_pdf.py` 與 `toc_from_bookmarks.py` 需要 `pypdf`。

```bash
python -m pip install pypdf
```

## 使用範例

**算頁數與書脊**

```bash
python scripts/page_math.py --trim 210x297 --pages 126 --paper-thickness 0.1 --binding perfect
```

輸出會告訴你要補幾頁、幾台、書脊多寬、封面展開尺寸。

**送印前預檢**

```bash
python scripts/preflight_pdf.py output/annual-2026-print.pdf --bleed 3 --trim 210x297
```

逐項給 PASS／WARN／FAIL，有 FAIL 就不該送印。

**核對目錄頁碼**

```bash
python scripts/toc_from_bookmarks.py output/annual-2026-print.pdf --offset -8 --markdown
```

## 適用與不適用

適用：

- **月刊／雙月刊**：固定欄目、短交期、每期重複同一套版型與檢查流程
- **季刊**：頁數較多、有專題策劃，需在固定節奏中安排三校與打樣
- **年度期刊／年刊／年鑑**：頁數最多、含年度回顧與廣告，最需要提早鎖定規格與頁數
- **會刊、紀念特刊、會員刊物、畫冊、展覽專刊**

不適用：小說、漫畫、學術期刊投稿審查流程、單純的平面設計（海報、名片）。

## 月刊、季刊、年度期刊的差異

三者流程相同，差在節奏與彈性：

| 類型 | 週期 | 頁數彈性 | 最容易出錯的地方 |
|---|---|---|---|
| 月刊 | 每月 | 低，頁數幾乎固定 | 截稿壓縮導致跳過三校 |
| 季刊 | 每季 | 中，可用專題調整 | 專題臨時加頁，台數與目錄全變 |
| 年度期刊 | 每年 | 高 | 隔年重做，規格與經驗沒有留下來 |

月刊與季刊靠「同一套母版重複使用」省時間；年度期刊靠「完整歸檔規格表」避免重來。這份 Skill 的階段 7（歸檔與交接）對三種都適用，對年度期刊尤其關鍵。

## 授權

採用 CC BY 4.0。可自由使用、修改與商用，請保留出處標註。