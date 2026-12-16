from __future__ import annotations

from typing import Any

import more_itertools

from ... import parser_subr, types

TOKENS = ['TABLE']
_KEYWORDS = {
    'CHECK', 'CONSTRAINT', 'CREATE', 'DEFAULT', 'EXISTS', 'FOREIGN', 'IF', 'KEY',
    'NOT', 'NULL', 'PRIMARY', 'REFERENCES', 'SELECT', 'TABLE', 'UNIQUE',
}


def _read_qualified_name(
    input_stream: more_itertools.peekable[types.Token], label: str,
) -> str:
    parts = [parser_subr.read_identifier(input_stream, label, reserved=_KEYWORDS)]
    if parser_subr.expect_token(input_stream, '.'):
        parts.append(parser_subr.read_identifier(input_stream, label, reserved=_KEYWORDS))
    return '.'.join(parts)


def _read_type_parameters(input_stream: more_itertools.peekable[types.Token]) -> list[str]:
    parameters: list[str] = []
    while True:
        token = next(input_stream, None)
        if token is None or not parser_subr.is_unsigned_integer(token.name):
            raise types.ParserError('Expected an unsigned integer type parameter')
        parameters.append(token.name)

        if parser_subr.expect_token(input_stream, ')'):
            return parameters
        parser_subr.ensure_token(input_stream, ',')


def _read_column(input_stream: more_itertools.peekable[types.Token]) -> dict[str, Any]:
    column: dict[str, Any] = {
        'name': parser_subr.read_identifier(input_stream, 'column name', reserved=_KEYWORDS),
        'type': _read_qualified_name(input_stream, 'column type'),
    }
    if parser_subr.expect_token(input_stream, '('):
        column['type_parameters'] = _read_type_parameters(input_stream)
    if parser_subr.expect_token(input_stream, 'NOT'):
        parser_subr.ensure_token(input_stream, 'NULL')
        column['nullable'] = False
    elif parser_subr.expect_token(input_stream, 'NULL'):
        column['nullable'] = True
    return column


def read(input_stream: more_itertools.peekable[types.Token]) -> types.Statement:
    args: dict[str, Any] = {}
    if parser_subr.expect_token(input_stream, 'IF'):
        parser_subr.ensure_token(input_stream, 'NOT')
        parser_subr.ensure_token(input_stream, 'EXISTS')
        args['if_not_exists'] = True

    args['table'] = _read_qualified_name(input_stream, 'table name')
    parser_subr.ensure_token(input_stream, '(')
    columns: list[dict[str, Any]] = []
    while True:
        columns.append(_read_column(input_stream))
        if parser_subr.expect_token(input_stream, ')'):
            break
        parser_subr.ensure_token(input_stream, ',')

    args['columns'] = columns
    return types.Statement(name='CREATE TABLE', args=args)
