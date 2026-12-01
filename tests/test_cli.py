"""Проверки утилиты через её пользовательскую точку входа."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[1]


class CliTests(unittest.TestCase):
    """Файлы, потоки вывода и коды завершения."""

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.work = Path(self.folder.name)
        self.source = self.work / "мой вход.cfg"
        self.output = self.work / "мой результат.toml"

    def invoke(self, *args):
        return subprocess.run(
            [ROOT / "run.sh", *args], cwd=self.work, capture_output=True,
            text=True, env={**os.environ, "PYTHON": sys.executable},
            check=False,
        )

    def test_paths_and_output_streams(self):
        self.source.write_text('[s => ?{print "да"}]', encoding="utf-8-sig")
        result = self.invoke("--input", self.source, "--output", self.output)
        self.assertEqual(result.returncode, os.EX_OK, result.stderr)
        self.assertEqual(result.stdout, "да\n")
        self.assertEqual(result.stderr, "")
        with self.output.open("rb") as stream:
            self.assertEqual(tomllib.load(stream), {"s": "да"})

    def test_error_preserves_previous_file(self):
        self.output.write_text("old", encoding="utf-8")
        for source in (b"[v => 0]", b"[v => ?{chr 55296}]", b"\xff"):
            with self.subTest(source=source):
                self.source.write_bytes(source)
                result = self.invoke("-i", self.source, "-o", self.output)
                self.assertNotEqual(result.returncode, os.EX_OK)
                self.assertIn(str(self.source), result.stderr)
                self.assertNotIn("Traceback", result.stderr)
                self.assertEqual(self.output.read_bytes(), b"old")

    def test_missing_file_and_unwritable_destination(self):
        missing = self.invoke("-i", self.source, "-o", self.output)
        self.assertNotEqual(missing.returncode, os.EX_OK)
        self.assertFalse(self.output.exists())
        self.source.write_text("[]", encoding="utf-8")
        failed = self.invoke("-i", self.source, "-o", self.work / "dir" / "x")
        self.assertNotEqual(failed.returncode, os.EX_OK)
        self.assertIn("dir", failed.stderr)

    def test_input_cannot_be_its_own_output(self):
        self.source.write_text("[]", encoding="utf-8")
        result = self.invoke("-i", self.source, "-o", self.source)
        self.assertNotEqual(result.returncode, os.EX_OK)
        self.assertEqual(self.source.read_bytes(), b"[]")

    def test_help_and_missing_flags(self):
        help_result = self.invoke("--help")
        self.assertEqual(help_result.returncode, os.EX_OK)
        self.assertIn("--output", help_result.stdout)
        self.assertNotEqual(self.invoke("-i", "x").returncode, os.EX_OK)
