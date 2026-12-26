import os
import subprocess
import sys
import unittest
from pathlib import Path

from more_itertools import peekable

from sql_lisfy import lexer, rep
from sql_lisfy.types import LexerError, ParserError, Statement


class LexerTests(unittest.TestCase):
    def test_whitespace_and_doubled_quotes(self):
        sql = "SELECT\t'it''s; fine',\n\"a\"\"b\"\rFROM\fitems"
        self.assertEqual(
            [token.name for token in lexer.read(peekable(sql))],
            ['SELECT', "'it''s; fine'", ',', '"a""b"', 'FROM', 'items'],
        )

    def test_comments_are_separators_not_part_of_tokens(self):
        sql = "SELECT */* outer /* inner */ ; */FROM-- ignored ;\ritems -- end of input"
        self.assertEqual(
            [token.name for token in lexer.read(peekable(sql))],
            ['SELECT', '*', 'FROM', 'items'],
        )

    def test_comment_markers_inside_quotes_are_not_comments(self):
        sql = "SELECT '-- here', \"a/*b*/\""
        self.assertEqual(
            [token.name for token in lexer.read(peekable(sql))],
            ['SELECT', "'-- here'", ',', '"a/*b*/"'],
        )

    def test_unterminated_tokens_raise_lexer_error(self):
        for sql in ("SELECT 'it''s", 'SELECT "a""b', 'SELECT /* outer /* inner */'):
            with self.subTest(sql=sql), self.assertRaisesRegex(LexerError, 'Unterminated'):
                rep.rep(sql)

class ParseTests(unittest.TestCase):
    def test_existing_select_repr_is_unchanged(self):
        sql = 'SELECT id, name FROM users'
        expected = (
            "name='SELECT' args={'select_list': ["
            "Expression(name='COLUMN REFERENCE', args={'columnname': 'id'}), "
            "Expression(name='COLUMN REFERENCE', args={'columnname': 'name'})], "
            "'from': [Expression(name='COLUMN REFERENCE', args={'columnname': 'users'})]}"
        )
        self.assertEqual(rep.read(sql), expected)
        self.assertEqual(rep.rep(sql), expected)
        self.assertEqual(rep.rep(' select\tid,\nname\r\nfrom users; '), expected)

    def test_select_all_preserves_parameters_and_aliases(self):
        stmt, = rep.parse_many('select all $12 as "FROM", u.* from public.users as u, labels')
        self.assertTrue(stmt.args['all'])
        param, wildcard = stmt.args['select_list']
        self.assertEqual(param.name, 'POSITIONAL PARAMETER')
        self.assertEqual(param.args['number'].name, '12')
        self.assertEqual(param.args['alias'], '"FROM"')
        self.assertEqual(wildcard.args, {'correlation': 'u', 'columnname': '*'})
        table, labels = stmt.args['from']
        self.assertEqual(table.args, {'correlation': 'public', 'columnname': 'users', 'alias': 'u'})
        self.assertEqual(labels.args, {'columnname': 'labels'})

    def test_distinct_with_and_without_on(self):
        plain, postgres = rep.parse_many(
            'SELECT DISTINCT id; SELECT DISTINCT ON (p.id, "FROM") p.id FROM people AS p'
        )
        self.assertTrue(plain.args['distinct'])
        self.assertNotIn('distinct_on', plain.args)
        self.assertTrue(postgres.args['distinct'])
        self.assertEqual(
            [exp.args for exp in postgres.args['distinct_on']],
            [{'correlation': 'p', 'columnname': 'id'}, {'columnname': '"FROM"'}],
        )

    def test_atoms_keep_their_existing_representation(self):
        stmt, = rep.parse_many("SELECT '', 0, 42.5, 人")
        self.assertEqual(
            [exp.args for exp in stmt.args['select_list']],
            [
                {'columnname': "''"}, {'columnname': '0'},
                {'correlation': '42', 'columnname': '5'}, {'columnname': '人'},
            ],
        )

    def test_bare_and_qualified_wildcards(self):
        stmt, = rep.parse_many('SELECT DISTINCT ON (u.*) *, u.* AS x FROM users AS u')
        self.assertEqual(
            [exp.args for exp in stmt.args['distinct_on']],
            [{'correlation': 'u', 'columnname': '*'}],
        )
        self.assertEqual(
            [exp.args for exp in stmt.args['select_list']],
            [{'columnname': '*'}, {'correlation': 'u', 'columnname': '*', 'alias': 'x'}],
        )

    def test_malformed_selects_raise_parser_error(self):
        for sql in (
            'SELECT', 'SELECT FROM users', 'SELECT id,', 'SELECT id, FROM users',
            'SELECT id AS', 'SELECT id AS FROM users', 'SELECT id AS 3',
            'SELECT a.', 'SELECT a., b', 'SELECT $', 'SELECT $0', 'SELECT $name',
            'SELECT $١', 'SELECT ALL DISTINCT id', 'SELECT DISTINCT ON (',
            'SELECT DISTINCT ON () id', 'SELECT DISTINCT ON (id,) id',
            'SELECT id FROM', 'SELECT id FROM table_name,', "SELECT id FROM 'a'",
            'SELECT id FROM table_name AS', 'SELECT id FROM table_name.*',
            'SELECT 2.foo', 'SELECT id + 1', 'SELECT id another',
            'SELECT * AS x', 'SELECT id, * AS x FROM users', 'SELECT DISTINCT ON (*) id',
        ):
            with self.subTest(sql=sql), self.assertRaises(ParserError):
                rep.rep(sql)

    def test_rejects_gaps_inside_parameters_and_decimals(self):
        for atom in (
            '$ 1', '$/*gap*/1', '$--x\n1', '1 .2', '1. 2', '1.--x\n2', '1 /* gap */ . 2',
        ):
            for sql in (f'SELECT {atom}', f'SELECT DISTINCT ON ({atom}) id'):
                with self.subTest(sql=sql), self.assertRaisesRegex(ParserError, 'after \\$|decimal'):
                    rep.parse_many(sql)

    def test_gaps_around_name_qualifiers_are_allowed(self):
        self.assertEqual(
            rep.parse_many('SELECT t . id, t/**/.* FROM s . t; CREATE TABLE s . t (id INT)'),
            rep.parse_many('SELECT t.id, t.* FROM s.t; CREATE TABLE s.t (id INT)'),
        )

    def test_leading_line_comments(self):
        expected = rep.parse_many("SELECT '--x'")
        for header in ('--', '--a\r', '--a\r\n--b\n', '--a;\n\n--b\n', '--/*\n/*--*/'):
            with self.subTest(header=header):
                self.assertEqual(rep.parse_many(f"{header}\nSELECT '--x'"), expected)
        self.assertEqual(rep.parse_many('--a\n--b'), [])
        with self.assertRaisesRegex(ParserError, 'Statement 2:'):
            rep.parse_many('--a;\n--b;\nSELECT id; SELECT')

    def test_rejects_unsupported_clauses_instead_of_truncating(self):
        for sql, unexpected in (
            ('SELECT id FROM users WHERE id', 'WHERE'),
            ('SELECT id FROM users ORDER BY id', 'ORDER'),
            ('SELECT id LIMIT 5', 'LIMIT'),
            ('SELECT id UNION SELECT name', 'UNION'),
            ('SELECT id FROM a JOIN b', 'JOIN'),
        ):
            with self.subTest(sql=sql), self.assertRaisesRegex(ParserError, unexpected):
                rep.rep(sql)

    def test_create_table(self):
        stmt, = rep.parse_many(
            'create table if not exists catalog."order items" ('
            'id INT not null, "coupon text" VARCHAR(40) NULL, cost numeric(10, 2), '
            'kind catalog.category)'
        )
        self.assertEqual(stmt.name, 'CREATE TABLE')
        self.assertEqual(
            stmt.args,
            {
                'if_not_exists': True,
                'table': 'catalog."order items"',
                'columns': [
                    {'name': 'id', 'type': 'INT', 'nullable': False},
                    {
                        'name': '"coupon text"', 'type': 'VARCHAR',
                        'type_parameters': ['40'], 'nullable': True,
                    },
                    {'name': 'cost', 'type': 'numeric', 'type_parameters': ['10', '2']},
                    {'name': 'kind', 'type': 'catalog.category'},
                ],
            },
        )
        self.assertIn("'table': 't'", rep.rep('CREATE TABLE t (id INT);'))

    def test_incomplete_or_unsupported_create_is_not_reported_as_success(self):
        for sql in (
            'CREATE', 'CREATE VIEW items', 'CREATE TABLE', 'CREATE TABLE t',
            'CREATE TABLE t ()', 'CREATE TABLE t. (id INT)', 'CREATE TABLE t (id)',
            'CREATE TABLE t (id INT,)', 'CREATE TABLE t (id INT NOT)',
            'CREATE TABLE t (id INT) unknown', 'CREATE TABLE IF EXISTS t (id INT)',
            'CREATE TABLE t (id VARCHAR())', 'CREATE TABLE t (id VARCHAR(size))',
            'CREATE TABLE t (id numeric(10,))', 'CREATE TABLE t (id INT PRIMARY KEY)',
        ):
            with self.subTest(sql=sql), self.assertRaises(ParserError):
                rep.rep(sql)

    def test_create_table_rejects_like_clauses(self):
        for sql in (
            'CREATE TABLE t (LIKE other)', 'CREATE TABLE t (id INT, like public.other)',
        ):
            with self.subTest(sql=sql), self.assertRaisesRegex(ParserError, '(?i)like'):
                rep.parse_many(sql)

        stmt, = rep.parse_many('CREATE TABLE t ("like" INT)')
        self.assertEqual(stmt.args['columns'], [{'name': '"like"', 'type': 'INT'}])

    def test_create_table_accepts_non_reserved_keywords_as_names(self):
        stmt, = rep.parse_many('CREATE TABLE IF NOT EXISTS key (key TEXT, if INT, exists INT)')
        self.assertEqual(stmt.args['table'], 'key')
        self.assertEqual([column['name'] for column in stmt.args['columns']], ['key', 'if', 'exists'])

    def test_script_splitting_preserves_quotes_and_skips_empty_statements(self):
        statements = rep.parse_many(
            ";; -- a comment with ;\nSELECT 'one;two'; /* ; */\n"
            'CREATE TABLE "a;b" (id INT); SELECT "a;b"'
        )
        self.assertEqual([type(stmt) for stmt in statements], [Statement] * 3)
        self.assertEqual([stmt.name for stmt in statements], ['SELECT', 'CREATE TABLE', 'SELECT'])
        self.assertEqual(statements[0].args['select_list'][0].args['columnname'], "'one;two'")
        self.assertEqual(statements[1].args['table'], '"a;b"')
        self.assertEqual(statements[2].args['select_list'][0].args['columnname'], '"a;b"')

    def test_single_statement_api_rejects_multiple_statements(self):
        with self.assertRaisesRegex(ParserError, 'parse_many'):
            rep.rep('SELECT id; SELECT name')

    def test_empty_input(self):
        for sql in ('', ' \t\n', '-- comment', '/* comment */; ;'):
            with self.subTest(sql=sql):
                self.assertIsNone(rep.rep(sql))
                self.assertEqual(rep.parse_many(sql), [])

class CLITests(unittest.TestCase):
    def run_cli(self, *args: str, input_text: str):
        env = os.environ.copy()
        env['PYTHONPATH'] = str(Path(__file__).resolve().parents[1] / 'src')
        return subprocess.run(
            [sys.executable, '-B', '-m', 'sql_lisfy', *args],
            input=input_text, text=True, capture_output=True, env=env, timeout=10,
            check=False,
        )

    def test_repl_reports_error_and_continues(self):
        result = self.run_cli(input_text='SELECT id AS\nSELECT name FROM items;\n')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('sql_lisfy> ', result.stdout)
        self.assertIn("'columnname': 'name'", result.stdout)
        self.assertIn('Error: Expected alias', result.stderr)
        self.assertNotIn('Traceback', result.stderr)

    def test_batch_reads_multiline_input_without_prompts(self):
        result = self.run_cli(
            '--batch', input_text="SELECT 'a;b'\nFROM items;\nCREATE TABLE x (id INT);",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, '')
        self.assertNotIn('sql_lisfy> ', result.stdout)
        select, create = result.stdout.splitlines()
        self.assertTrue(select.startswith("name='SELECT'"))
        self.assertTrue(create.startswith("name='CREATE TABLE'"))

    def test_invalid_batch_emits_no_partial_output(self):
        result = self.run_cli('--batch', input_text='SELECT id; SELECT id FROM')
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, '')
        self.assertIn('Error: Statement 2:', result.stderr)
        self.assertNotIn('Traceback', result.stderr)
