import re
from collections.abc import Iterator

import more_itertools

from . import lexer, parser, parser_subr, types

_LEADING_LINE_COMMENTS = re.compile(r'(?:--[^\r\n]*(?:\r\n?|\n|\Z))+')


def _split_statements(sql: str) -> Iterator[tuple[list[types.Token], list[int]]]:
    # Skip long comment headers in one match instead of one character at a time.
    if header := _LEADING_LINE_COMMENTS.match(sql):
        sql = sql[header.end():]

    tokens, gaps = lexer._read_with_gaps(more_itertools.peekable(sql))
    statement: list[types.Token] = []
    statement_gaps: list[int] = []
    for index, token in enumerate(tokens):
        if token.name == ';':
            if statement:
                yield statement, statement_gaps
                statement = []
                statement_gaps = []
        else:
            if statement and index in gaps:
                statement_gaps.append(len(statement))
            statement.append(token)
    if statement:
        yield statement, statement_gaps


def _reject_split_atoms(tokens: list[types.Token], gaps: list[int]) -> None:
    """Reject gaps inside positional parameters and decimals of a parsed statement."""
    for index in gaps:
        left, right = tokens[index - 1].name, tokens[index].name
        if left == '$':
            raise types.ParserError('Expected a positive integer immediately after $')
        if (left == '.' and parser_subr.is_unsigned_integer(right)) or (
            right == '.' and parser_subr.is_unsigned_integer(left)
        ):
            raise types.ParserError('Unexpected gap in a decimal literal')


def _parse_statement(tokens: list[types.Token], gaps: list[int]) -> types.Statement:
    stream = more_itertools.peekable(tokens)
    result = parser.read(stream)
    extra = stream.peek(None)
    if extra is not None:
        raise types.ParserError(f'Unexpected token after {result.name}: {extra.name!r}')
    _reject_split_atoms(tokens, gaps)
    return result


def parse_many(sql: str) -> list[types.Statement]:
    """Parse semicolon-separated statements without executing them."""
    results: list[types.Statement] = []
    for index, (tokens, gaps) in enumerate(_split_statements(sql), start=1):
        try:
            results.append(_parse_statement(tokens, gaps))
        except types.ParserError as error:
            raise types.ParserError(f'Statement {index}: {error}') from error
    return results


def read(arg: str) -> str | None:
    statements = _split_statements(arg)
    statement = next(statements, None)
    if statement is None:
        return None
    if next(statements, None) is not None:
        raise types.ParserError('Expected one statement; use parse_many() for a SQL script')

    return str(_parse_statement(*statement))


def eval(arg: str | None) -> str | None:
    if arg:
        return arg


def print(arg: str | None) -> str | None:
    if arg:
        return arg


def rep(arg: str) -> str | None:
    return print(eval(read(arg)))
