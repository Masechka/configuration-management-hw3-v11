"""Вычисление константных выражений и формирование TOML."""

import json
from collections.abc import Callable

import tomli_w
from lark import Transformer_NonRecursive, v_args
from lark.exceptions import VisitError

from .syntax import ConfigError, parse


def problem(position, message):
    """Привязать диагностику к узлу дерева или лексеме."""
    return ConfigError(f"{position.line}:{position.column}: {message}")


@v_args(meta=True)
class Evaluator(Transformer_NonRecursive):
    """Обходить дерево снизу вверх с окружением одного документа."""

    def __init__(self, emit):
        """Сохранить получателя сообщений print и завести таблицу имён."""
        super().__init__()
        self.constants = {}
        self.emit = emit

    def number(self, meta, children):
        """Преобразовать десятичный литерал в целое."""
        try:
            return int(children[0])
        except ValueError as error:
            raise problem(meta, "слишком длинный литерал числа") from error

    def string(self, meta, children):
        """Раскодировать строку и проверить представимость в UTF-8."""
        try:
            value = json.loads(children[0])
            value.encode("utf-8")
            return value
        except ValueError as error:
            raise problem(meta, "недопустимая строка или escape-код") from error

    def declaration(self, meta, children):
        """Связать имя с уже вычисленным значением."""
        name, value = children
        if name in self.constants:
            raise problem(name, f"повторное объявление константы {name}")
        self.constants[str(name)] = value

    def reference(self, meta, children):
        """Найти ранее объявленную константу."""
        name, = children
        if name not in self.constants:
            raise problem(meta, f"неизвестная константа {name}")
        return self.constants[name]

    def pair(self, meta, children):
        """Оставить ключ вместе с его позицией для проверки повторов."""
        return tuple(children)

    def dictionary(self, meta, children):
        """Собрать пары в словарь с уникальными ключами."""
        result = {}
        for key, value in children:
            if key in result:
                raise problem(key, f"повторный ключ {key}")
            result[str(key)] = value
        return result

    def expression(self, meta, children):
        """Вернуть значение операции внутри ?{...}."""
        return children[0]

    def add(self, meta, children):
        """Сложить два целых операнда."""
        left, right = children
        if not isinstance(left, int) or not isinstance(right, int):
            raise problem(meta, "операция + ожидает два числа")
        return left + right

    def character(self, meta, children):
        """Вернуть символ, допустимый для строки Unicode в TOML."""
        code, = children
        try:
            value = chr(code)
            value.encode("utf-8")
            return value
        except (TypeError, ValueError, OverflowError) as error:
            raise problem(meta, "chr ожидает код символа Unicode") from error

    def display(self, meta, children):
        """Напечатать значение и вернуть его без изменения типа."""
        value, = children
        message = value if isinstance(value, str) else json.dumps(
            value, ensure_ascii=False,
        )
        self.emit(message)
        return value

    def start(self, meta, children):
        """Выбрать итоговый словарь после обработки объявлений."""
        result = children[-1]
        if not isinstance(result, dict):
            raise problem(meta, "для записи в TOML требуется словарь")
        return result


def translate(source: str, emit: Callable[[str], None] = print) -> str:
    """Преобразовать программу в TOML и направить вывод print в emit."""
    tree = parse(source)
    try:
        result = Evaluator(emit).transform(tree)
    except VisitError as error:
        if isinstance(error.orig_exc, ConfigError):
            raise error.orig_exc from error
        raise
    return tomli_w.dumps(result)
