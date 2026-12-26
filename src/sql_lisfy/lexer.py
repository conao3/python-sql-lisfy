from __future__ import annotations

from collections.abc import Callable

import more_itertools

from . import subr, types

TERMINATING_MACRO_CHARS_ = ' "\'()[].,$:;'
OP_CHARS = '+-*/<>=~!@#%^&|`?'
TERMINATING_MACRO_CHARS = TERMINATING_MACRO_CHARS_ + OP_CHARS


def _read_quoted(input_stream: more_itertools.peekable[str], quote: str) -> types.Token:
    chars = [next(input_stream)]
    for char in input_stream:
        chars.append(char)
        if char == quote:
            if input_stream.peek(None) != quote:
                return types.Token(name=''.join(chars))
            chars.append(next(input_stream))

    raise types.LexerError(f'Unterminated {quote} quote')


def read_quote(input_stream: more_itertools.peekable[str]) -> types.Token:
    return _read_quoted(input_stream, "'")


def read_double_quote(input_stream: more_itertools.peekable[str]) -> types.Token:
    return _read_quoted(input_stream, '"')


def read_single_token(input_stream: more_itertools.peekable[str]) -> types.Token:
    token = subr.reader.read_char(input_stream, recursive_p=True)
    return types.Token(name=token)


def read_token(input_stream: more_itertools.peekable[str]) -> types.Token:
    chars: list[str] = []
    while (peek := input_stream.peek(None)) is not None:
        if peek.isspace() or peek in TERMINATING_MACRO_CHARS:
            break
        chars.append(next(input_stream))

    return types.Token(name=''.join(chars))


def _second_char(input_stream: more_itertools.peekable[str]) -> str | None:
    try:
        return input_stream[1]
    except IndexError:
        return None


def _comment_kind(input_stream: more_itertools.peekable[str]) -> str | None:
    first = input_stream.peek(None)
    if first == '-' and _second_char(input_stream) == '-':
        return '--'
    if first == '/' and _second_char(input_stream) == '*':
        return '/*'
    return None


def _skip_comment(input_stream: more_itertools.peekable[str], kind: str) -> None:
    next(input_stream)
    next(input_stream)
    if kind == '--':
        for char in input_stream:
            if char in '\r\n':
                break
        return

    depth = 1
    for char in input_stream:
        if char == '/' and input_stream.peek(None) == '*':
            next(input_stream)
            depth += 1
        elif char == '*' and input_stream.peek(None) == '/':
            next(input_stream)
            depth -= 1
            if depth == 0:
                return

    raise types.LexerError('Unterminated block comment')


def read_op(input_stream: more_itertools.peekable[str]) -> types.Token:
    chars: list[str] = []
    while (peek := input_stream.peek(None)) is not None and peek in OP_CHARS:
        if chars and _comment_kind(input_stream):
            break
        chars.append(next(input_stream))

    return types.Token(name=''.join(chars))


macro_handler: dict[str, Callable[[more_itertools.peekable[str]], types.Token]] = {
    **dict.fromkeys(OP_CHARS, read_op),
    **dict.fromkeys('()[].,$:;', read_single_token),
    '"': read_double_quote,
    "'": read_quote,
}


def _read_with_gaps(input_stream: more_itertools.peekable[str]) -> tuple[list[types.Token], set[int]]:
    """Return tokens and the indexes of those preceded by whitespace or a comment."""
    res: list[types.Token] = []
    gaps: set[int] = set()

    while True:
        peek = input_stream.peek(None)
        if peek is None:
            return res, gaps

        if peek.isspace():
            subr.reader.skip_whitespace(input_stream)
            gaps.add(len(res))
            continue

        kind = _comment_kind(input_stream)
        if kind is not None:
            _skip_comment(input_stream, kind)
            gaps.add(len(res))
            continue

        handler = macro_handler.get(peek, read_token)
        res.append(handler(input_stream))


def read(
    input_stream: more_itertools.peekable[str],
    eof_error_p: bool = True,
    eof_value: list[types.Token] | None = None,
    recursive_p: bool = False,
) -> list[types.Token]:
    return _read_with_gaps(input_stream)[0]
