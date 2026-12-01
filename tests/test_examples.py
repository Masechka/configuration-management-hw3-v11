"""Сверка двух предметных примеров с эталонными документами."""

import tomllib
import unittest
from pathlib import Path

from src.compiler import translate

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class ExampleTests(unittest.TestCase):
    """Проверить полный результат и сообщения каждого примера."""

    def test_examples(self):
        for name, lines in (("greenhouse", []), ("planetarium", ["Планеты"])):
            with self.subTest(example=name):
                source = (EXAMPLES / f"{name}.cfg").read_text(encoding="utf-8")
                messages = []
                actual = tomllib.loads(translate(source, messages.append))
                with (EXAMPLES / f"{name}.toml").open("rb") as stream:
                    self.assertEqual(actual, tomllib.load(stream))
                self.assertEqual(messages, lines)
