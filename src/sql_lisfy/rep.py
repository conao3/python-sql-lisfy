from collections.abc import Iterator

import more_itertools

from . import lexer, parser, types


def _split_statements(sql: str) -> Iterator[list[types.Token]]:
    statement: list[types.Token] = []
    for token in lexer.read(more_itertools.peekable(sql)):
        if token.name == ';':
            if statement:
                yield statement
                statement = []
        else:
            statement.append(token)
    if statement:
        yield statement


def _parse_statement(tokens: list[types.Token]) -> types.Statement:
    stream = more_itertools.peekable(tokens)
    result = parser.read(stream)
    extra = stream.peek(None)
    if extra is not None:
        raise types.ParserError(f'Unexpected token after {result.name}: {extra.name!r}')
    return result


def parse_many(sql: str) -> list[types.Statement]:
    """Parse semicolon-separated statements without executing them."""
    results: list[types.Statement] = []
    for index, tokens in enumerate(_split_statements(sql), start=1):
        try:
            results.append(_parse_statement(tokens))
        except types.ParserError as error:
            raise types.ParserError(f'Statement {index}: {error}') from error
    return results


def read(arg: str) -> str | None:
    statements = _split_statements(arg)
    tokens = next(statements, None)
    if tokens is None:
        return None
    if next(statements, None) is not None:
        raise types.ParserError('Expected one statement; use parse_many() for a SQL script')

    return str(_parse_statement(tokens))


def eval(arg: str | None) -> str | None:
    if arg:
        return arg


def print(arg: str | None) -> str | None:
    if arg:
        return arg


def rep(arg: str) -> str | None:
    return print(eval(read(arg)))
