from __future__ import annotations

from collections.abc import Collection

import more_itertools

from . import types


def ensure_token(
    input_stream: more_itertools.peekable[types.Token],
    ensure: str,
) -> types.Token:
    peek = input_stream.peek(None)
    if peek is None:
        raise types.ParserError(f'Expected {ensure!r} but reached end of input')

    if peek.name.upper() != ensure:
        raise types.ParserError(f'Expected {ensure!r} but got {peek.name!r}')

    return next(input_stream)


def peek_expect_token(
    input_stream: more_itertools.peekable[types.Token],
    expect: str | Collection[str],
    allow_eof: bool = False,
) -> bool:
    peek = input_stream.peek(None)
    if peek is None:
        return allow_eof

    return peek.name.upper() in ((expect,) if isinstance(expect, str) else expect)


def expect_token(
    input_stream: more_itertools.peekable[types.Token],
    expect: str | Collection[str],
    allow_eof: bool = False,
) -> bool:
    if not peek_expect_token(input_stream, expect, allow_eof=allow_eof):
        return False

    next(input_stream, None)
    return True


def expect_eof(input_stream: more_itertools.peekable[types.Token]) -> bool:
    return input_stream.peek(None) is None


def _is_identifier(name: str, reserved: Collection[str]) -> bool:
    if len(name) > 2 and name.startswith('"') and name.endswith('"'):
        return True
    return name.isidentifier() and name.upper() not in reserved


def read_identifier(
    input_stream: more_itertools.peekable[types.Token],
    label: str = 'identifier',
    *,
    reserved: Collection[str] = (),
) -> str:
    peek = input_stream.peek(None)
    if peek is None:
        raise types.ParserError(f'Expected {label} but reached end of input')
    if not _is_identifier(peek.name, reserved):
        raise types.ParserError(f'Expected {label} but got {peek.name!r}')
    return next(input_stream).name


def is_unsigned_integer(name: str) -> bool:
    return name.isascii() and name.isdecimal()


def read_expr_positional_parameter(input_stream: more_itertools.peekable[types.Token]) -> types.Expression:
    ensure_token(input_stream, '$')
    number = next(input_stream, None)
    if number is None or not is_unsigned_integer(number.name) or not number.name.strip('0'):
        raise types.ParserError('Expected a positive integer after $')
    return types.Expression(name='POSITIONAL PARAMETER', args={'number': number})


def read_expr_column_reference(
    input_stream: more_itertools.peekable[types.Token],
    *,
    reserved: Collection[str] = (),
    allow_atoms: bool = True,
) -> types.Expression:
    peek = input_stream.peek(None)
    if allow_atoms and peek is not None:
        atom = peek.name
        if atom == '*' or atom.startswith("'") or is_unsigned_integer(atom):
            next(input_stream)
            # Keep the original representation for literals, including dotted decimals.
            args = {'columnname': atom}
            if is_unsigned_integer(atom) and expect_token(input_stream, '.'):
                fraction = next(input_stream, None)
                if fraction is None or not is_unsigned_integer(fraction.name):
                    raise types.ParserError('Expected digits after the decimal point')
                args = {'correlation': atom, 'columnname': fraction.name}
            return types.Expression(name='COLUMN REFERENCE', args=args)

    name = read_identifier(input_stream, reserved=reserved)
    if expect_token(input_stream, '.'):
        if allow_atoms and expect_token(input_stream, '*'):
            columnname = '*'
        else:
            columnname = read_identifier(input_stream, 'name after "."', reserved=reserved)
        return types.Expression(
            name='COLUMN REFERENCE',
            args={'correlation': name, 'columnname': columnname},
        )

    return types.Expression(name='COLUMN REFERENCE', args={'columnname': name})


def read_expr(
    input_stream: more_itertools.peekable[types.Token],
    *,
    reserved: Collection[str] = (),
) -> types.Expression:
    if peek_expect_token(input_stream, '$'):
        return read_expr_positional_parameter(input_stream)

    return read_expr_column_reference(input_stream, reserved=reserved)


def read_expr_list(
    input_stream: more_itertools.peekable[types.Token],
    *,
    reserved: Collection[str] = (),
) -> list[types.Expression]:
    ensure_token(input_stream, '(')
    if expect_token(input_stream, ')'):
        return []

    res: list[types.Expression] = []
    while True:
        res.append(read_expr(input_stream, reserved=reserved))
        if expect_token(input_stream, ')'):
            return res
        ensure_token(input_stream, ',')
