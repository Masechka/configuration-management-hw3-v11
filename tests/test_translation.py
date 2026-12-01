"""Вычисления во время трансляции и обратное чтение результата."""

import tomllib
import unittest

from src.compiler import translate
from src.syntax import ConfigError


class TranslationTests(unittest.TestCase):
    """От значений языка до значений в разобранном TOML."""

    def check_document(self, source, expected, messages=()):
        output = []
        actual = translate(source, output.append)
        self.assertEqual(tomllib.loads(actual), expected)
        self.assertEqual(output, list(messages))

    def test_constants_and_nested_calls(self):
        self.check_document(
            "var x := 63 var y := ?{+ x 1} "
            "[n => ?{+ y 2}, s => ?{print ?{chr ?{+ y 1}}}]",
            {"n": 66, "s": "A"}, ["A"],
        )

    def test_dictionary_valued_constant(self):
        self.check_document(
            'var D := [msg => "Да", child => []] '
            'var N := [nested => ?{print(D)}] ?{print N}',
            {"nested": {"msg": "Да", "child": {}}},
            ['{"msg": "Да", "child": {}}',
             '{"nested": {"msg": "Да", "child": {}}}'],
        )

    def test_print_order_and_types(self):
        self.check_document(
            "var x := ?{print 4} [a => ?{+ ?{print x} ?{print 5}}]",
            {"a": 9}, ["4", "4", "5"],
        )

    def test_string_escapes_and_unicode(self):
        self.check_document(
            r'[s => "\"\\\n\t\u0001😀", empty => "", last => ?{chr 1114111}]',
            {"s": '"\\\n\t\x01😀', "empty": "", "last": chr(1114111)},
        )

    def test_normal_and_empty_dictionaries(self):
        self.check_document("[]", {})
        self.check_document(
            "[_ => [X => 1], X => 2, x => [X => 3]]",
            {"_": {"X": 1}, "X": 2, "x": {"X": 3}},
        )

    def test_nested_tables_and_expressions(self):
        depth = 64
        expression = "?{+ 1 " * depth + "1" + "}" * depth
        source = "[child => " * depth + expression + "]" * depth
        value = tomllib.loads(translate(source))
        for _ in range(depth):
            value = value["child"]
        self.assertEqual(value, depth + 1)

    def test_keyword_spelling_in_name_positions(self):
        self.check_document(
            "var var := 65 [var => ?{chr var}, print => 2, chr => 3]",
            {"var": "A", "print": 2, "chr": 3},
        )

    def test_semantic_errors(self):
        cases = (
            "var x := 1 var x := 2 []", "[a => [x => 1, x => 2]]",
            "[v => ?{+ missing 1}]", "var x := ?{+ x 1} []",
            "var y := ?{+ x 1} var x := 1 []", '[v => ?{+ "x" 1}]',
            "[v => ?{+ 1 []}]", '[v => ?{chr "A"}]', "[v => ?{chr 55296}]",
            "[v => ?{chr 1114112}]", r'[s => "\q"]', r'[s => "\ud800"]',
            "?{+ 1 2}",
        )
        for source in cases:
            with self.subTest(source=source), self.assertRaises(ConfigError):
                translate(source)

    def test_error_points_to_nested_call(self):
        with self.assertRaisesRegex(ConfigError, r"2:9:"):
            translate('[\n a => ?{chr "x"}]')

    def test_constant_scope_is_per_document(self):
        translate("var a := 1 []")
        with self.assertRaisesRegex(ConfigError, "a"):
            translate("[v => ?{+ a 1}]")
