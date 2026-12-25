<p align="center"><img src="docs/assets/banner.png" alt="sql-lisfy: Turns SQL queries into structured Lisp-like S-expressions" width="880"></p>
<p align="center"><strong>Turns SQL queries into structured Lisp-like S-expressions</strong></p>
<p align="center"><a href="https://github.com/conao3/python-sql-lisfy/stargazers"><img src="https://img.shields.io/github/stars/conao3/python-sql-lisfy?style=flat" alt="GitHub stars"></a></p>
<p align="center"><a href="#installation">Installation</a> | <a href="#usage">Usage</a> | <a href="#supported-syntax">Supported syntax</a> | <a href="#license">License</a></p>
<h1>sql-lisfy</h1>

A SQL parser that transforms SQL queries into structured S-expression representations.

## Overview

sql-lisfy parses a small SQL subset into a tree of Pydantic models. It does not connect to a database or execute SQL. The REPL and single-statement API display the model as text; use the script API to work with the models directly.

## Requirements

- Python 3.11 or higher

## Installation

```bash
pip install sql-lisfy
```

Or with Poetry:

```bash
poetry add sql-lisfy
```

## Usage

### Interactive REPL

Start the interactive SQL parser:

```bash
sql-lisfy
```

Enter one statement per line. The final semicolon is optional. Invalid input
prints an error without ending the session.

```text
sql_lisfy> SELECT id, name FROM users;
```

You can also start the REPL with `python -m sql_lisfy`.

### SQL scripts

Use `--batch` to read a script from standard input, with no interactive prompts:

```bash
sql-lisfy --batch < queries.sql
```

Separate statements with semicolons. Semicolons in quotes or comments do not
split statements, and empty statements are ignored. Batch mode prints one
model per statement. If any statement fails, it writes an error to standard
error, exits with status 1, and prints no models.

### Programmatic usage

```python
from sql_lisfy import rep

# Single statement: the same text the REPL displays, or None for empty input.
print(rep.rep("SELECT id, name FROM users;"))

# Multiple statements: a list of Statement models.
create, select = rep.parse_many(
    "CREATE TABLE users (id INT NOT NULL, name VARCHAR(80));"
    "SELECT id, name FROM users;"
)
print(create.args["columns"][0])  # {'name': 'id', 'type': 'INT', 'nullable': False}
print(select.name)                # SELECT
```

Invalid or unsupported input raises `LexerError` or `ParserError` from
`sql_lisfy.types`. The single-statement API rejects multiple statements
rather than returning just the first one.

## Supported syntax

- `SELECT` with comma-separated simple items, including column names,
  one-part qualifiers (`u.id`), wildcards (`*`, `u.*`), simple
  numeric and string literals, and positive positional parameters (`$1`).
  Explicit `AS` aliases, `ALL`, `DISTINCT`, and PostgreSQL-style
  `DISTINCT ON (...)` are supported.
- Optional `FROM` with a comma-separated list of table names, with optional
  schema qualifications and explicit `AS` aliases.
- Basic `CREATE TABLE [IF NOT EXISTS]` with an optional schema, column names,
  single-word types (optionally schema-qualified), unsigned integer type
  parameters (`NUMERIC(10, 2)`), and column `NULL` / `NOT NULL`.
  Type parameter values are kept as strings in the model.
- SQL-style doubled quotes in single-quoted strings and double-quoted
  identifiers, `--` line comments, and nested `/* ... */` block comments.

This is not a full SQL parser. Clauses such as `WHERE`, `JOIN`,
`ORDER BY`, and `LIKE` in `CREATE TABLE` are not supported. Neither are
general expressions and table constraints.

## Development

Run the offline tests with the project's dependencies already installed:

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

## License

Apache-2.0
