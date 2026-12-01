"""Правила записи чисел, словарей, объявлений и выражений."""

import unittest

from src.syntax import ConfigError, parse


class SyntaxTests(unittest.TestCase):
    """Границы лексики и грамматики варианта 11."""

    def test_all_constructs(self):
        text = (
            'var _Rate := 12 var NAME := [text => "да"] '
            '[var => [], _ => ?{+ _Rate ?{+ 1 2}}, '
            'result => ?{print NAME}, letter => ?{chr(65)}]'
        )
        self.assertEqual(parse(text).data, "start")

    def test_rejects_malformed_input(self):
        cases = (
            "", "[x => 0]", "[x => 01]", "[x => -1]", "[x => 1.5]",
            "[a1 => 2]", "[имя => 1]", "varx := 1 []", "[a = 2]",
            "[a => 1 b => 2]", "[a => 1,]", "[] []", "[x => x]",
            "var x = 1 []", '[a => "unfinished]', "[a => [b => 1]",
            "[x => ?{+ 1}]", "[x => ?{+ 1 2 3}]", "[x => ?{foo 1}]",
            "[x => ?{printfoo}]", "[x => ?{chrA}]", "[x => ?{chr}]",
            "[x => ?{print 1 2}]", "[] trailing",
        )
        for source in cases:
            with self.subTest(source=source), self.assertRaises(ConfigError):
                parse(source)

    def test_error_position(self):
        with self.assertRaisesRegex(ConfigError, "2:7"):
            parse("[\n a => 0]")
