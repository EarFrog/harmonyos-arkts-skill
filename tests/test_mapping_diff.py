import runpy
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "scripts/compare_mappings.py"
compare = runpy.run_path(str(SCRIPT))["compare"]


class MappingDiffTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.before = Path(folder.name) / "before"
        self.after = Path(folder.name) / "after"

    def test_multiple_segments_new_and_unmapped_images(self):
        self.before.write_text("""100-200 r--p 0 00:00 1 /system/a.so
Pss: 4 kB
200-300 r-xp 0 00:00 1 /system/a.so
Pss: 8 kB
300-400 rw-p 0 00:00 0 [heap]
Pss: 128 kB
400-500 r--p 0 00:00 2 /old.hap
Pss: 2 kB
""")
        self.after.write_text("""100-200 r--p 0 00:00 1 /system/a.so
Pss: 10 kB
200-300 r-xp 0 00:00 2 /other/a.so
Pss: 9 kB
""")
        result = compare(self.before, self.after)
        self.assertEqual(result["mapped_images_delta_kib"], 5)
        self.assertEqual([row["delta_kib"] for row in result["rows"]], [9, -2, -2])
        self.assertIsNone(result["rows"][0]["before_kib"])

    def test_hidumper_and_bad_inputs(self):
        row = ("Size Rss Pss Clean Dirty Clean Dirty Swap SwapPss Counts Category Name\n"
               "40 10 8 0 0 0 0 0 0 2 .so /app/path with spaces.so\n")
        self.before.write_text(row)
        self.after.write_text(row)
        self.assertEqual(compare(self.before, self.after)["mapped_images_delta_kib"], 0)
        for candidate in ("", row + row, "100-200 r--p 0 00:00 1 /app/a.so\n",
                          "100-200 r--p 0 00:00 1 /app/a.so\nPss: 1 kB\n"):
            with self.subTest(candidate=candidate), self.assertRaises(ValueError):
                self.after.write_text(candidate)
                compare(self.before, self.after)

    def test_reject_concatenated_exports_and_invalid_ranges(self):
        mapping = "1000-2000 r--p 00000000 00:00 1 /app/a.so\nPss: 4 kB\n"
        self.before.write_text(mapping)
        for second in (
            mapping, mapping.replace("1000-2000", "1fff-3100"),
            mapping.replace("1000-2000", "4000-3000"),
            "2000-3000 r--p 0000 00:00\n",
            "read failed: incomplete snapshot\n",
        ):
            with self.subTest(second=second), self.assertRaises(ValueError):
                self.after.write_text(mapping + second)
                compare(self.before, self.after)

    def test_anonymous_region_and_deleted_mapping(self):
        data = """1000-2000 rw-p 00000000 00:00 0
Pss: 1 kB
VmFlags: rd wr
2000-3000 r-xp 00001000 08:01 77 /system/lib/ld-musl.so.1 (deleted)
Pss: 2 kB
SwapPss: 3 kB
"""
        self.before.write_text(data)
        self.after.write_text(data.replace("Pss: 2", "Pss: 4"))
        result = compare(self.before, self.after)
        self.assertEqual(result["mapped_images_delta_kib"], 2)
        self.assertEqual(len(result["rows"]), 1)

    def test_reject_invalid_hidumper_totals(self):
        heading = "Size Rss Pss Clean Dirty Clean Dirty Swap SwapPss Counts Category Name\n"
        row = "0 0 0 0 0 0 1 .so /app/a.so\n"
        self.before.write_text(heading + "40 20 8 " + row)
        for values in ("40 20 21 ", "40 41 21 "):
            with self.subTest(values=values), self.assertRaises(ValueError):
                self.after.write_text(heading + values + row)
                compare(self.before, self.after)
