import csv
import io
import json
import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).parents[1] / "scripts/queue_report.py"
summarize = runpy.run_path(str(SCRIPT))["summarize"]
HEADER = "scenario,task,status,submit_us,start_us,end_us,consume_us\n"


class QueueReportTest(unittest.TestCase):
    def test_nearest_rank_and_total_are_per_completed_task(self):
        # The longest waits have the shortest executions. End-to-end latency is constant.
        rows = "".join(f"ui,{i},done,0,{i},100,105\n" for i in range(100, 0, -1))
        result = summarize(io.StringIO(HEADER + rows))["ui"]
        self.assertEqual(result["queue"], {"n": 100, "p50_us": 50, "p95_us": 95, "p99_us": 99})
        self.assertEqual(result["execute"]["p95_us"], 94)
        self.assertEqual(result["delivery"]["p95_us"], 5)
        self.assertEqual(result["total"]["p95_us"], 105)
        self.assertIsNone(result["unused_execution"])

    def test_failed_stale_and_cancelled_work_do_not_bias_completion(self):
        result = summarize(io.StringIO(HEADER + """fg,1,done,7,7,7,7
fg,2,stale,0,1,501,
fg,3,error,0,10,100,
fg,4,cancelled,1,4,44,
fg,5,error,1,4,,
bg,1,cancelled,0,,,
bg,2,error,0,,,
"""))
        self.assertEqual(result["fg"]["counts"], {"done": 1, "stale": 1, "error": 2, "cancelled": 1})
        self.assertEqual(result["fg"]["total"]["n"], 1)
        self.assertEqual(result["fg"]["total"]["p99_us"], 0)
        self.assertEqual(result["fg"]["unused_execution"],
                         {"n": 3, "p50_us": 90, "p95_us": 500, "p99_us": 500})
        self.assertEqual(result["bg"]["counts"], {"cancelled": 1, "error": 1})
        for metric in ("queue", "execute", "delivery", "total", "unused_execution"):
            self.assertIsNone(result["bg"][metric])

    def test_invalid_csv_duplicate_identity_and_timestamp_gaps(self):
        for rows in (
            "", " ,1,done,0,1,2,3", "ui,,done,0,1,2,3", "ui,1,unknown,0,,,",
            "ui,1,done,0,1,2,3\n ui , 1 ,error,4,,,",
            "ui,1,error,,,,", "ui,1,done,0,1,2,", "ui,1,stale,0,1,,",
            "ui,1,cancelled,0,,2,", "ui,1,error,0,1,,3", "ui,1,done,2,1,3,4",
            "ui,1,stale,0,2,1,", "ui,1,done,0,1,3,2", "ui,1,error,-1,,,",
            "ui,1,done,0,1.5,2,3", "ui,1,done,0,1,2", "ui,1,done,0,1,2,3,4",
            '"unclosed,1,done,0,1,2,3',
        ):
            with self.subTest(rows=rows), self.assertRaises((ValueError, csv.Error)):
                summarize(io.StringIO(HEADER + rows))

    def test_cli_reads_bom_and_rejects_bad_rows_without_partial_report(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "任务.csv"
            path.write_text(HEADER + "前台,1,done,1000,41000,44000,45000\n", encoding="utf-8-sig")
            command = [sys.executable, str(SCRIPT), str(path)]
            ok = subprocess.run(command, capture_output=True, text=True, check=True)
            self.assertEqual(json.loads(ok.stdout)["前台"]["total"]["p50_us"], 44000)
            with path.open("a", encoding="utf-8") as stream:
                stream.write("前台,2,done,12,10,30,40\n")
            bad = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(bad.returncode, 0)
            self.assertEqual(bad.stdout, "")
            self.assertIn("row 3", bad.stderr)
