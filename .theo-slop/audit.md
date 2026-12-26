# Stage 1 audit

16 source files under src/sql_lisfy and tests/test_sql_lisfy.py, read in full. Paths below are relative to `src/sql_lisfy`. All seven findings require independent review. Lack of internal callers does not establish external disuse. See `api-surface.before.txt` for the CLI, public definitions, model fields and explicit re-exports.

No unconditional passes or vacuous assertions among 21 tests. CLI tests assert captured process behavior.

No fixed sleeps or victim sleeps. The CLI subprocess timeout is a guard.

No redundant explanatory comments. Literal representation and wildcard comments explain grammar and compatibility.

## 1. bug

`parser_subr.py:76-81`

SELECT $ 1 and SELECT $/*gap*/1 both yield parameter 1. The lexer discards separators before the parser checks the number. Require adjacent digits for a positional parameter.

## 2. bug

`parser_subr.py:94-102`

SELECT 1 /* gap */ . 2 yields the same decimal model as SELECT 1.2. Preserve token positions to distinguish separated digits and punctuation.

## 3. redundant wrappers

`rep.py:52-63`

eval and print both return truthy input unchanged and otherwise return None. read yields either a nonempty model string or None, so both calls in rep are identities on its output. Direct calls with an empty string still need separate consideration.

## 4. unused metadata

`parsers/{create/__init__,create/table,select/__init__,select/index_}.py:8-9`

Four TOKENS lists have no readers. Dispatch matches SELECT, CREATE and TABLE directly with expect_token.

## 5. unused options

`lexer.py:104-126, parser.py:8-25, subr/reader.py:16-32,67-115`

lexer.read ignores eof_error_p, eof_value and recursive_p. parser.read, read_char and peek_char ignore recursive_p. Keyword callers can still depend on these signatures.

## 6. unused helpers

`parser_subr.py:48, subr/itertools.py:11, subr/subr.py:5, subr/reader.py:35-115, types.py:19`

No production or test entry point calls expect_eof, takewhile_inclusive, trap, skip_whitespace_and_ensure or ensure_char, or raises EvalError. Only ensure_char calls peek_char. The subr package exposes these modules.

## 7. duplicated guard

`parser.py:14-25, parsers/__init__.py:10-14`

parser.read handles EOF before delegating to parsers.read on the same unconsumed stream. The second EOF check is unreachable through that path. Direct parsers.read calls still require a guard.

Reproduce both parser findings with the locked dependencies.

```sh
PYTHONPATH=src python -c 'from sql_lisfy.rep import parse_many as p; assert p("SELECT $ 1") == p("SELECT $/*gap*/1") == p("SELECT $1"); assert p("SELECT 1 /* gap */ . 2") == p("SELECT 1.2")'
```
