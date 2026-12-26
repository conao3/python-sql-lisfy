# Stage 2 independent disproof

Reviewed `520226c0adf838eca278547d2d04ba4d53c44839`. **3 survived, 3 disproved, 3 vetoed.**

Seven audit findings plus one lead each from 10wh.md and ci-wins.md. Vetoes protect public API compatibility.

Python 3.12.14 with baseline.json dependencies. All 21 unittest cases passed. In-memory checks compared lexer tokens, rep.rep and rep.parse_many for SELECT items and DISTINCT ON. Both bugs lose adjacency before parsing. Validate raw boundaries privately without changing Token fields, public token streams or parser signatures.

No sleeps or cancellation victims. Preserve the CLI subprocess timeout of 10 seconds. CLI assertions check real process behavior. No vacuous tests or removable grammar comments found.

## 1. Split positional parameters (survived)

parser_subr.py:76-81 checks positivity after lexer.read discards separators. SELECT $ 1, $/*gap*/1 and $--x\n1 each produced the same tokens and model as $1 when tested individually. The README specifies positive positional parameters. The malformed SELECT tests reject $0 and $name but miss gaps. Require adjacent digits while keeping the number Token and alias behavior.

## 2. Split decimal literals (survived)

parser_subr.py:94-102 accepts separate unsigned integers around a dot. SELECT 1 .2, 1. 2, 1.--x\n2 and 1 /* gap */ . 2 each matched 1.2. Numeric components cannot be unquoted identifiers here. Preserve the existing correlation and columnname representation tested for 42.5. Keep t . id valid and leave qualified table names alone.

## 3. Bypassing eval and print (disproved)

rep.py:52-63 calls both public functions on the interactive CLI path. Direct calls map an empty string to None. Temporarily replacing rep.eval with a function returning "custom" changed rep.rep("SELECT 1") to "custom". Bypassing the calls changes observable behavior for consumers. Default output equivalence alone establishes no bug or measured win.

## 4. TOKENS lists (vetoed)

Dispatch uses expect_token directly, but parsers.create, create.table, select and select.index_ expose importable TOKENS lists. Runtime reads returned ["CREATE"], ["TABLE"], ["SELECT"] and [] respectively. Removing any breaks public attribute access.

## 5. Reader options (vetoed)

lexer.read accepted all three keywords and returned [] at EOF despite a nonempty fallback. parser.read honored a positional fallback. lexer.read_single_token passes recursive_p=True to read_char and ensure_char forwards recursive_p to peek_char. Preserve keyword names, argument order, defaults and existing EOF semantics even where values are ignored.

## 6. Helpers and EvalError (vetoed)

Direct calls succeeded for parser_subr.expect_eof, itertools.takewhile_inclusive, subr.trap, reader.skip_whitespace_and_ensure and reader.ensure_char. The last uses peek_char. subr/__init__.py explicitly re-exports all three modules. types.EvalError remains a catchable LisfyError subclass. Internal call counts cannot justify deleting these imports.

## 7. EOF guards (disproved)

parser.py:14-25 supports a caller-supplied EOF value. parsers/__init__.py:10-14 is independently callable. Both raised ParserError("Unexpected EOF") on fresh empty streams by default. Removing the inner guard changes direct diagnostics and removing the outer handling loses fallback behavior. The repeated peek on the delegated path has no demonstrated cost worth a refactor.

## 10wh. Contiguous leading line comments (survived)

The anchored match in 10wh.md follows lexer._skip_comment CR, LF and EOF boundaries. CRLF consumes an extra whitespace character already skipped by the lexer. Only the 1 MiB header workload clears 1.5x. Keep lexer.read and the original SQL suffix intact, including quoted markers, nested comments, statement numbering and atomic batch errors.

Repeated the 10wh.md comparison with 12 pairs alternating AB and BA, timing only the calls including match and slice. Checked every result against the 100-statement reference outside timing. Median A/B was 7.570x with the header (third smallest 7.424x) and 1.004x without. Also matched models or exception types and messages for 56 prefix/suffix combinations including CR, LF, CRLF, quotes and invalid scripts.

## ci. Poetry cache savings (disproved)

ci-wins.md compares one local cold install with reuse of a local environment on Python 3.12. CI provisions Poetry after setup-python on Python 3.14. The estimate omits cache transfer, save and setup costs. No hosted net gain or deterministic test reduction is established. Leave ci.yml and actions.lock unchanged.

WORKFLOW_ACTIONS_LOCK_NEEDED: no
