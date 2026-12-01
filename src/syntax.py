"""Синтаксический анализ исходного текста по грамматике Lark."""

from pathlib import Path

from lark import Lark, Tree, UnexpectedInput


class ConfigError(ValueError):
    """Ошибка в исходной конфигурации."""


GRAMMAR = Path(__file__).with_name("language.lark")
PARSER = Lark.open(
    str(GRAMMAR),
    parser="lalr",
    propagate_positions=True,
    maybe_placeholders=False,
)


def parse(source: str) -> Tree:
    """Вернуть дерево программы или сообщить позицию первой ошибки."""
    try:
        return PARSER.parse(source)
    except UnexpectedInput as error:
        position = f"{error.line}:{error.column}"
        raise ConfigError(f"{position}: синтаксическая ошибка") from error
