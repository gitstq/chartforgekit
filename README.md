# ChartForgeKit

零依赖 Python SVG 图表生成：柱状图、折线图、饼图与环图，带「整齐数」坐标轴刻度、网格线、图例和数值/百分比标签。只用标准库，输出可直接嵌入网页或文档的独立 SVG 字符串。

[繁體中文](README.zh-TW.md) · [English](README.en.md)

## 功能

- 柱状图：支持负数（零线以下）、数值标签、自定义颜色与 Y 轴标题
- 折线图：单/多系列、数据点标记、多系列自动图例
- 饼图 / 环图：百分比标签、图例、单片与零值切片处理
- 坐标轴刻度：1/2/5×10ⁿ 整齐步长（`nice_ticks`），数字紧凑格式化（`1,200`、`15k`、`2.5M`）
- 所有文本自动 XML 转义；输入校验（空数据、长度不一致、非有限数、饼图负数等）
- CLI 与 JSON spec 两种入口

## 用法

```python
from chartforgekit import bar_chart, line_chart, pie_chart

svg = bar_chart(["一月", "二月", "三月"], [120, 95, 160], title="销量")
open("sales.svg", "w").write(svg)

line_chart(["Q1", "Q2"], {"网页": [10, 14], "App": [8, 19]})
pie_chart(["A", "B", "C"], [50, 30, 20], donut=True)
```

命令行：

```bash
python3 chartforgekit.py bar  --data "一月:120,二月:95" --title 销量 -o sales.svg
python3 chartforgekit.py line --series "网页=10,14" --series "App=8,19" --labels "Q1,Q2" -o trend.svg
python3 chartforgekit.py pie  --data "A:50,B:30,C:20" -o share.svg
python3 chartforgekit.py donut --data "A:50,B:50" -o ring.svg
python3 chartforgekit.py --json spec.json -o out.svg   # {"type":"bar","labels":[...],"values":[...]}
```

## 测试

```bash
python3 -m unittest discover -s tests -v
```

## 许可

MIT，见 [LICENSE](LICENSE)。
