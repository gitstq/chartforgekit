import json
import os
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from chartforgekit import (bar_chart, format_number, line_chart, main,
                           nice_ticks, parse_pairs, pie_chart, render_spec)

NS = "{http://www.w3.org/2000/svg}"


def parse(svg):
    return ET.fromstring(svg)


class TestTicks(unittest.TestCase):
    def test_basic_range(self):
        ticks = nice_ticks(0, 97)
        self.assertEqual(ticks[0], 0)
        self.assertGreaterEqual(ticks[-1], 97)

    def test_step_is_nice(self):
        ticks = nice_ticks(0, 97)
        steps = {round(b - a, 9) for a, b in zip(ticks, ticks[1:])}
        self.assertEqual(len(steps), 1)
        self.assertIn(steps.pop(), (10, 20, 25, 50))

    def test_negative_range(self):
        ticks = nice_ticks(-30, 50)
        self.assertLessEqual(ticks[0], -30)
        self.assertGreaterEqual(ticks[-1], 50)
        self.assertIn(0, ticks)

    def test_equal_bounds(self):
        ticks = nice_ticks(5, 5)
        self.assertLess(ticks[0], 5)
        self.assertGreater(ticks[-1], 5)

    def test_swapped_bounds(self):
        self.assertEqual(nice_ticks(100, 0), nice_ticks(0, 100))

    def test_small_decimals(self):
        ticks = nice_ticks(0, 0.003)
        self.assertGreaterEqual(ticks[-1], 0.003)
        self.assertLess(ticks[1] - ticks[0], 0.01)

    def test_bad_count(self):
        with self.assertRaises(ValueError):
            nice_ticks(0, 1, count=1)

    def test_non_finite(self):
        with self.assertRaises(ValueError):
            nice_ticks(0, float("inf"))


class TestFormatNumber(unittest.TestCase):
    def test_zero(self):
        self.assertEqual(format_number(0), "0")

    def test_thousands_separator(self):
        self.assertEqual(format_number(1200), "1,200")

    def test_abbreviation(self):
        self.assertEqual(format_number(15000), "15k")
        self.assertEqual(format_number(2_500_000), "2.5M")

    def test_decimal_trim(self):
        self.assertEqual(format_number(0.30000004), "0.3")

    def test_negative(self):
        self.assertEqual(format_number(-42), "-42")


class TestBar(unittest.TestCase):
    def test_valid_svg_with_bars(self):
        root = parse(bar_chart(["A", "B", "C"], [10, 20, 15], title="Sales"))
        rects = root.findall(f".//{NS}rect")
        self.assertGreaterEqual(len(rects), 4)  # background + 3 bars
        self.assertIn("Sales", "".join(root.itertext()))

    def test_negative_values(self):
        svg = bar_chart(["up", "down"], [5, -5])
        parse(svg)
        self.assertIn("-5", svg)

    def test_escapes_labels(self):
        svg = bar_chart(["<script>"], [1])
        self.assertNotIn("<script>", svg)
        self.assertIn("&lt;script&gt;", svg)

    def test_mismatched_lengths(self):
        with self.assertRaises(ValueError):
            bar_chart(["A"], [1, 2])

    def test_empty(self):
        with self.assertRaises(ValueError):
            bar_chart([], [])

    def test_too_small(self):
        with self.assertRaises(ValueError):
            bar_chart(["A"], [1], width=50)

    def test_custom_colors_and_no_values(self):
        svg = bar_chart(["A"], [7], colors=["#ff0000"], show_values=False)
        self.assertIn("#ff0000", svg)

    def test_y_label(self):
        self.assertIn("units", bar_chart(["A"], [1], y_label="units"))


class TestLine(unittest.TestCase):
    def test_single_series_list(self):
        svg = line_chart(["Jan", "Feb"], [3, 9])
        parse(svg)
        self.assertIn("polyline", svg)
        self.assertIn("circle", svg)

    def test_multi_series_legend(self):
        svg = line_chart(["Q1", "Q2"], {"Web": [1, 2], "App": [2, 3]})
        self.assertEqual(svg.count("polyline"), 2)
        self.assertIn("Web", svg)
        self.assertIn("App", svg)

    def test_pairs_input(self):
        svg = line_chart(["a", "b"], [("S", [1, 2])])
        self.assertIn("polyline", svg)

    def test_single_point(self):
        parse(line_chart(["only"], [42]))

    def test_no_markers(self):
        self.assertNotIn("circle", line_chart(["a", "b"], [1, 2],
                                              markers=False))

    def test_series_length_mismatch(self):
        with self.assertRaises(ValueError):
            line_chart(["a", "b"], {"S": [1]})


class TestPie(unittest.TestCase):
    def test_pie_slices_and_percent(self):
        svg = pie_chart(["A", "B", "C"], [50, 30, 20])
        parse(svg)
        self.assertEqual(svg.count("<path"), 3)
        self.assertIn("50.0%", svg)

    def test_donut(self):
        svg = pie_chart(["A", "B"], [1, 3], donut=True)
        parse(svg)
        self.assertIn("75.0%", svg)

    def test_single_slice_circle(self):
        svg = pie_chart(["All"], [10])
        parse(svg)
        self.assertIn("<circle", svg)

    def test_zero_slice_skipped(self):
        svg = pie_chart(["A", "B", "C"], [10, 0, 10])
        self.assertEqual(svg.count("<path"), 2)

    def test_negative_rejected(self):
        with self.assertRaises(ValueError):
            pie_chart(["A", "B"], [5, -1])

    def test_zero_total_rejected(self):
        with self.assertRaises(ValueError):
            pie_chart(["A"], [0])


class TestCliAndSpec(unittest.TestCase):
    def test_parse_pairs(self):
        labels, values = parse_pairs("Apples:10, Pears: 6.5")
        self.assertEqual(labels, ["Apples", "Pears"])
        self.assertEqual(values, [10.0, 6.5])

    def test_parse_pairs_bad(self):
        with self.assertRaises(ValueError):
            parse_pairs("Apples")
        with self.assertRaises(ValueError):
            parse_pairs("Apples:many")

    def test_render_spec_bar(self):
        svg = render_spec({"type": "bar", "labels": ["A"], "values": [3]})
        parse(svg)

    def test_render_spec_donut(self):
        svg = render_spec({"type": "donut", "labels": ["A", "B"],
                           "values": [1, 1]})
        parse(svg)

    def test_render_spec_unknown(self):
        with self.assertRaises(ValueError):
            render_spec({"type": "radar", "labels": [], "values": []})

    def test_cli_writes_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "c.svg")
            rc = main(["bar", "--data", "A:10,B:20", "--title", "T",
                       "-o", out])
            self.assertEqual(rc, 0)
            with open(out, encoding="utf-8") as fh:
                parse(fh.read())

    def test_cli_json_spec(self):
        with tempfile.TemporaryDirectory() as tmp:
            spec = os.path.join(tmp, "s.json")
            out = os.path.join(tmp, "c.svg")
            with open(spec, "w", encoding="utf-8") as fh:
                json.dump({"type": "pie", "labels": ["A", "B"],
                           "values": [2, 3]}, fh)
            self.assertEqual(main(["--json", spec, "-o", out]), 0)
            self.assertTrue(os.path.exists(out))

    def test_cli_bad_data_returns_2(self):
        self.assertEqual(main(["bar", "--data", "A:many"]), 2)


if __name__ == "__main__":
    unittest.main()
