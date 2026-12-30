# ChartForgeKit

零依賴 Python SVG 圖表產生：柱狀圖、折線圖、圓餅圖與環圈圖，帶「整齊數」座標軸刻度、格線、圖例和數值/百分比標籤。只用標準函式庫，輸出可直接嵌入網頁或文件的獨立 SVG 字串。

[简体中文](README.md) · [English](README.en.md)

## 功能

- 柱狀圖：支援負數（零線以下）、數值標籤、自訂顏色與 Y 軸標題
- 折線圖：單/多系列、資料點標記、多系列自動圖例
- 圓餅圖 / 環圈圖：百分比標籤、圖例、單片與零值切片處理
- 座標軸刻度：1/2/5×10ⁿ 整齊步長（`nice_ticks`），數字緊湊格式化（`1,200`、`15k`、`2.5M`）
- 所有文字自動 XML 跳脫；輸入驗證（空資料、長度不一致、非有限數、圓餅圖負數等）
- CLI 與 JSON spec 兩種入口

## 用法

```python
from chartforgekit import bar_chart, line_chart, pie_chart

svg = bar_chart(["一月", "二月", "三月"], [120, 95, 160], title="銷量")
open("sales.svg", "w").write(svg)

line_chart(["Q1", "Q2"], {"網頁": [10, 14], "App": [8, 19]})
pie_chart(["A", "B", "C"], [50, 30, 20], donut=True)
```

命令列：

```bash
python3 chartforgekit.py bar  --data "一月:120,二月:95" --title 銷量 -o sales.svg
python3 chartforgekit.py line --series "網頁=10,14" --series "App=8,19" --labels "Q1,Q2" -o trend.svg
python3 chartforgekit.py pie  --data "A:50,B:30,C:20" -o share.svg
python3 chartforgekit.py donut --data "A:50,B:50" -o ring.svg
python3 chartforgekit.py --json spec.json -o out.svg
```

## 測試

```bash
python3 -m unittest discover -s tests -v
```

## 授權

MIT，見 [LICENSE](LICENSE)。
