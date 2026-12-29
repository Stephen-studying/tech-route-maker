import tempfile
import unittest
from pathlib import Path

from tech_route_maker.cli import main
from tech_route_maker.ingest import build_evidence_pack


class WorkspaceTests(unittest.TestCase):
    def test_init_preflights_all_outputs_and_protects_the_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            route = folder / "tech-route.json"
            report = folder / "QUALITY_REPORT.md"
            source = folder / "source.md"
            args = ["init", "--output", str(route)]
            report.write_bytes(b"keep report")
            with self.assertRaises(SystemExit):
                main(args + ["--quality-report"])
            self.assertFalse(route.exists())
            self.assertFalse(source.exists())
            route.write_bytes(b"my edits")
            source.write_bytes(b"my evidence")
            with self.assertRaises(SystemExit):
                main(args)
            self.assertEqual(route.read_bytes(), b"my edits")
            self.assertEqual(report.read_bytes(), b"keep report")
            self.assertEqual(main(args + ["--force", "--quality-report"]), 0)
            self.assertNotEqual(route.read_bytes(), b"my edits")
            self.assertNotEqual(report.read_bytes(), b"keep report")
            with self.assertRaises(SystemExit):
                main(["init", "--output", str(source), "--force"])
            self.assertEqual(source.read_bytes(), b"my evidence")

    def test_ingest_excludes_outputs_and_retains_ids(self):
        for subdir in ("evidence-pack", "."):
            with self.subTest(subdir=subdir), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                out = root / subdir
                (root / "notes.md").write_text("notes", encoding="utf-8")
                paths = build_evidence_pack([root], out)
                before = [p.read_bytes() for p in paths[:2]]
                paths = build_evidence_pack([root], out)
                self.assertEqual(before, [p.read_bytes() for p in paths[:2]])
                self.assertEqual(paths[2]["source_count"], 1)
                original = paths[2]["sources"][0]["id"]
                (root / "a.md").write_text("new", encoding="utf-8")
                records = build_evidence_pack([root], out)[2]["sources"]
                self.assertEqual(len(records), 2)
                self.assertEqual(records[1]["id"], original)
                self.assertNotEqual(records[0]["id"], original)
