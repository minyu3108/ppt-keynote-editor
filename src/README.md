# 開發說明

`index.html` 是組出來的，**不要直接改**，改 `src/index.template.html` 再組一次。

```
python3 build.py              # 組成 index.html（只需要 Python）
python3 tests/run.py          # 功能檢查
python3 tests/compare.py      # 和 PowerPoint 的 PDF 比對跑板
```

測試要先裝一次：`pip install playwright`、`playwright install chromium`；跑板比對另外需要 poppler（`pdftotext`）。

跑板比對的簡報放 `tests/decks/`，同檔名的 `.pptx` 和 PowerPoint 匯出的 `.pdf` 一組。這個資料夾不會被 commit。

## 第三方內容

| 檔案 | 來源 | 授權 |
|---|---|---|
| `vendor/jszip.min.js` | JSZip 3.10.2 | MIT 或 GPL-3.0 |
| `vendor/UTIF.js` | UTIF 3.1.0 | MIT |
| `vendor/wmfjs.min.js` | rtf.js 的 WMFJS | MIT |
| `fonts/fonts.css`、`fonts2.css` | Tinos、Arimo、Carlito、Selawik、Gelasio、Caladea（子集） | OFL 1.1；Caladea 為 Apache 2.0 |
| `fonts/fonts3.css` | Foxit Symbol（PDFium） | BSD，見 `fonts/LICENSE_FOXIT.txt` |
| `fonts/fonts4.css` | JhEmb、JhLightEmb（Selawik 的字形）、CarlitoLtEmb（Carlito 的字形），字寬和字距調整改成和微軟正黑體、Calibri Light 一樣；由 `fonts/mkwidth.py` 依 `font-widths.json` 產生，不含微軟的字型 | OFL 1.1 |
