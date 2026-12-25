from __future__ import annotations

from typing import Any

import more_itertools

from ... import parser_subr, types

TOKENS = []

RESERVED_KEYWORDS = [
    'WITH',
    'SELECT',
    'FROM',
    'WHERE',
    'GROUP',
    'HAVING',
    'WINDOW',
    'UNION',
    'INTERSECT',
    'EXCEPT',
    'ORDER',
    'LIMIT',
    'OFFSET',
    'FETCH',
    'FOR',
]
_EXPRESSION_KEYWORDS = {*RESERVED_KEYWORDS, 'ALL', 'AS', 'DISTINCT', 'JOIN', 'ON'}


def read_all_distinct(input_stream: more_itertools.peekable[types.Token], args: dict[str, Any]) -> None:
    if parser_subr.expect_token(input_stream, 'ALL'):
        args['all'] = True
    elif parser_subr.expect_token(input_stream, 'DISTINCT'):
        args['distinct'] = True
        if parser_subr.expect_token(input_stream, 'ON'):
            exps = parser_subr.read_expr_list(input_stream, reserved=_EXPRESSION_KEYWORDS)
            if not exps:
                raise types.ParserError('DISTINCT ON requires at least one expression')
            args['distinct_on'] = exps


def _read_alias(input_stream: more_itertools.peekable[types.Token], exp: types.Expression) -> None:
    if parser_subr.expect_token(input_stream, 'AS'):
        exp.args['alias'] = parser_subr.read_identifier(
            input_stream, 'alias', reserved=_EXPRESSION_KEYWORDS,
        )


def read_select_list(input_stream: more_itertools.peekable[types.Token], args: dict[str, Any]) -> None:
    res: list[types.Expression] = []
    while True:
        if parser_subr.expect_token(input_stream, '*'):
            # A bare wildcard is a select item, not an expression, so it takes no alias.
            exp = types.Expression(name='COLUMN REFERENCE', args={'columnname': '*'})
        else:
            exp = parser_subr.read_expr(input_stream, reserved=_EXPRESSION_KEYWORDS)
            _read_alias(input_stream, exp)
        res.append(exp)

        if not parser_subr.expect_token(input_stream, ','):
            break

    args['select_list'] = res


def read_from_item(input_stream: more_itertools.peekable[types.Token]) -> types.Expression:
    exp = parser_subr.read_expr_column_reference(
        input_stream, reserved=_EXPRESSION_KEYWORDS, allow_atoms=False,
    )
    _read_alias(input_stream, exp)
    return exp


def read_from(input_stream: more_itertools.peekable[types.Token], args: dict[str, Any]) -> None:
    if not parser_subr.expect_token(input_stream, 'FROM'):
        return

    res: list[types.Expression] = []
    while True:
        res.append(read_from_item(input_stream))
        if not parser_subr.expect_token(input_stream, ','):
            break

    args['from'] = res


def read(input_stream: more_itertools.peekable[types.Token]) -> types.Statement:
    args: dict[str, Any] = {}
    read_all_distinct(input_stream, args)
    read_select_list(input_stream, args)
    read_from(input_stream, args)

    return types.Statement(name='SELECT', args=args)
