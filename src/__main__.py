"""Командная строка транслятора."""

import argparse
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

from .compiler import translate
from .syntax import ConfigError


def arguments(argv):
    """Прочитать обязательные пути входного файла и результата."""
    parser = argparse.ArgumentParser(
        prog="v11-toml", description="Учебный конфигурационный язык → TOML",
    )
    parser.add_argument("-i", "--input", required=True, type=Path,
                        help="исходный файл в UTF-8")
    parser.add_argument("-o", "--output", required=True, type=Path,
                        help="выходной файл TOML в UTF-8")
    return parser.parse_args(argv)


def save_output(path, text):
    """Атомарно заменить результат после успешной записи."""
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
    try:
        temporary.write_text(text, encoding="utf-8")
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def main(argv=None):
    """Запустить трансляцию, вернуть код завершения для оболочки."""
    args = arguments(argv)
    try:
        if args.input.resolve() == args.output.resolve():
            raise ConfigError("пути входного и выходного файла совпадают")
        source = args.input.read_text(encoding="utf-8-sig")
        result = translate(source)
        save_output(args.output, result)
    except (ConfigError, UnicodeError) as error:
        print(f"{args.input}: {error}", file=sys.stderr)
        return 1
    except OSError as error:
        print(f"Ошибка файла: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
