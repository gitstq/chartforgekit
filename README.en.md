# ChartForgeKit

Zero-dependency SVG charts in pure Python: bar, line, pie and donut charts with "nice number" axis ticks, gridlines, legends, and value/percentage labels. Standard library only; output is a standalone SVG string ready to embed in a page or document.

[简体中文](README.md) · [繁體中文](README.zh-TW.md)

## Features

- Bar charts: negative values below the zero line, value labels, custom colors, Y-axis title
- Line charts: single or multiple series, point markers, automatic legend for multi-series
- Pie / donut charts: percentage labels, legend, single-slice and zero-slice handling
- Axis ticks at 1/2/5×10ⁿ steps (`nice_ticks`); compact number labels (`1,200`, `15k`, `2.5M`)
- All text is XML-escaped; inputs are validated (empty data, length mismatch, non-finite values, negative pie slices)
- CLI and JSON-spec entry points

## Usage

```python
from chartforgekit import bar_chart, line_chart, pie_chart

svg = bar_chart(["Jan", "Feb", "Mar"], [120, 95, 160], title="Sales")
open("sales.svg", "w").write(svg)

line_chart(["Q1", "Q2"], {"Web": [10, 14], "App": [8, 19]})
pie_chart(["A", "B", "C"], [50, 30, 20], donut=True)
```

Command line:

```bash
python3 chartforgekit.py bar  --data "Jan:120,Feb:95" --title Sales -o sales.svg
python3 chartforgekit.py line --series "Web=10,14" --series "App=8,19" --labels "Q1,Q2" -o trend.svg
python3 chartforgekit.py pie  --data "A:50,B:30,C:20" -o share.svg
python3 chartforgekit.py donut --data "A:50,B:50" -o ring.svg
python3 chartforgekit.py --json spec.json -o out.svg   # {"type":"bar","labels":[...],"values":[...]}
```

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## License

MIT — see [LICENSE](LICENSE).
