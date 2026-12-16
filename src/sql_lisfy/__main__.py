import argparse
import sys
from collections.abc import Sequence

from . import rep, types


def main(argv: Sequence[str] | None = None) -> int:
    cli = argparse.ArgumentParser(
        prog='sql-lisfy', description='Parse a subset of SQL into structured models.',
    )
    cli.add_argument('--batch', action='store_true', help='parse a SQL script from stdin')
    if cli.parse_args(argv).batch:
        try:
            statements = rep.parse_many(sys.stdin.read())
        except types.LisfyError as error:
            print(f'Error: {error}', file=sys.stderr)
            return 1
        for statement in statements:
            print(statement)
        return 0

    while True:
        try:
            text = input('sql_lisfy> ')
        except (EOFError, KeyboardInterrupt):
            return 0

        try:
            result = rep.rep(text)
        except types.LisfyError as error:
            print(f'Error: {error}', file=sys.stderr)
            continue
        if result:
            print(result)


if __name__ == '__main__':
    raise SystemExit(main())
