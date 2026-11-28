<p align="center"><img src="docs/assets/banner.png" alt="sql-lisfy: Turns SQL queries into structured Lisp-like S-expressions" width="880"></p>
<p align="center"><strong>Turns SQL queries into structured Lisp-like S-expressions</strong></p>
<p align="center"><a href="https://github.com/conao3/python-sql-lisfy/stargazers"><img src="https://img.shields.io/github/stars/conao3/python-sql-lisfy?style=flat" alt="GitHub stars"></a></p>
<p align="center"><a href="#installation">Installation</a> | <a href="#usage">Usage</a> | <a href="#features">Features</a> | <a href="#license">License</a></p>
<h1>sql-lisfy</h1>

A SQL parser that transforms SQL queries into structured S-expression representations.

## Overview

sql-lisfy parses SQL statements and converts them into Lisp-like S-expressions, providing a structured and programmatically accessible format. The parser includes a lexer for tokenization and a statement parser that supports SELECT and CREATE statements.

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

Then enter SQL statements at the prompt:

```
sql_lisfy> SELECT id, name FROM users
```

### Programmatic Usage

```python
from sql_lisfy import rep

# Parse a SQL statement
result = rep.rep("SELECT id, name FROM users")
print(result)
```

## Features

- Lexical analysis of SQL tokens including operators, strings, and identifiers
- Statement parsing for SELECT and CREATE TABLE queries
- Structured output using Pydantic models
- Interactive REPL for testing and experimentation

## License

Apache-2.0
