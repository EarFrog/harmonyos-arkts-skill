import runpy
import unittest
from pathlib import Path


SCRIPT = Path(__file__).parents[1] / "scripts/import_graph.py"
analyze = runpy.run_path(str(SCRIPT))["analyze"]


class ImportGraphTest(unittest.TestCase):
    def test_static_cycle_and_dynamic_return_edge_are_distinct(self):
        report = analyze("""=== Module Dependency Graph ===
Total Nodes: 4

Node: &A/Index&
  File: A/Index.ets
  Dependencies:
    [static] &B/X&
    [static] &A/Helper&
    [dynamic] &C/Y& (specifier: relative/path)

Node: &A/Helper&
  Dependencies:
    -> &B/X&

Node: &B/X&
  Dependencies:
    -> &A/Index&

Node: &C/Y&
  Dependencies:
    [static] &A/Index&""".splitlines())
        self.assertEqual(report["file_nodes"], 4)
        self.assertEqual(report["module_count"], 3)
        self.assertEqual(report["static_components"], [["A", "B"]])
        self.assertEqual(report["components_including_dynamic"], [["A", "B", "C"]])
        self.assertEqual(len(report["edges"]), 4)
        a = next(m for m in report["modules"] if m["id"] == "A")
        self.assertEqual((a["static_in"], a["static_out"]), (2, 1))
        ab = next(e for e in report["edges"] if e["to"] == "B")
        self.assertEqual(ab["example_line"], 7)

    def test_module_identity_and_target_only_records(self):
        report = analyze("""Node: &entry/Index&
  Dependencies:
    [static] @normalized:N&&&@org/ui/Index&1.2.3
    [static] @normalized:N&Lib&com.demo&@org/ui/View&2
    -> @package:pkg_modules/.ohpm/record/pkg_modules/@org/ui/Foo
    -> @package:node_modules/@org/util/Index
    [static] com.example&@org/util/Bar&1
    [static] @normalized:Y&&&libapp.so&
    [static] @bundle:com.app/feature/ets/utils/Main
    [dynamic] @ohos:taskpool (specifier: @ohos.taskpool)""".splitlines())
        self.assertIsNone(report["declared_nodes"])
        self.assertEqual({m["id"] for m in report["modules"]}, {
            "entry", "@org/ui", "@org/util", "libapp.so", "com.app/feature", "@ohos:taskpool",
        })
        self.assertEqual(len(report["edges"]), 5)

    def test_large_specifier_does_not_change_the_target(self):
        long_name = "x" * 1_000_000
        report = analyze([
            "Node: &entry/Index&", "Dependencies:",
            f"[dynamic] @ohos:taskpool (specifier: {long_name})",
            "[static] @ohos:taskpool",
        ])
        self.assertEqual(
            {(e["to"], e["kind"]) for e in report["edges"]},
            {("@ohos:taskpool", "dynamic"), ("@ohos:taskpool", "static")},
        )

    def test_windows_paths_keep_identity_instead_of_merging_a_drive(self):
        data = analyze([
            r"Node: C:\app\entry\Index.ets", "Dependencies:",
            r"[static] C:\app\service\Index.ets",
            "Node: C:/app/service/Index.ets", "Dependencies:",
            "[dynamic] C:/app/entry/Index.ets",
        ])
        self.assertEqual(data["static_components"], [])
        self.assertEqual(data["components_including_dynamic"],
                         [["C:/app/entry/Index.ets", "C:/app/service/Index.ets"]])

    def test_deep_dependency_chain(self):
        def lines():
            for i in range(3000):
                yield f"Node: &mod{i}/Index&"
                yield "Dependencies:"
                if i < 2999:
                    yield f"[static] &mod{i + 1}/Index&"
                yield ""

        report = analyze(lines())
        self.assertEqual(report["module_count"], 3000)
        self.assertEqual(report["components_including_dynamic"], [])

    def test_rejects_inconsistent_or_incomplete_captures(self):
        node = "Node: &A/Index&\n  Dependencies:\n"
        for text in (
            "", "Total Nodes: 2\n" + node, "Total nodes: 0\n" + node,
            "Total Nodes: 1\nTotal nodes: 1\n" + node, node + "\n" + node,
            "[static] &B&", node + "[unknown] &B&", node + "[static] @normalized:N&",
            node + "[static] @normalized:N&&&@org/",
            node + "[static] @package:pkg_modules/@org/",
            "Total Nodes: 1\nNode: &A/Index&", node + "\n[static] &B&",
            node + "[dynamic] &B& (specifier: truncated", "Node: @bundle:\n  Dependencies:",
        ):
            with self.subTest(log=text), self.assertRaises(ValueError):
                analyze(text.splitlines())
