# SQL Analyst Agent with Guardrails

Machine Learning Exam Project — Fall 2026

## Overview

An AI-powered SQL analyst that answers natural language
questions about an e-commerce database.

The agent generates, validates and executes read-only SQL
queries and provides answers based on actual database results.

## Technologies

- Python 3.13
- PydanticAI
- OpenRouter
- SQLite
- SQLGlot
- Pytest
- Python-dotenv

## Architecture

User Question → LLM Agent → Database Schema →
SQL Generation → SQL Validation → SQL Execution → Final Answer

The agent uses two tools:

- `get_database_schema()` — retrieves the database structure.
- `execute_sql()` — validates and executes read-only SQL queries.

## Database

The project uses reproducible synthetic e-commerce data:

| Table | Records |
|---|---:|
| Customers | 100 |
| Products | 50 |
| Orders | 1000 |
| Order items | 2959 |

## Security and Failure Handling

- Structural SQL validation using SQLGlot.
- Read-only database connections.
- SQLite authorizer restrictions.
- Prevention of destructive and multiple SQL statements.
- Query result limit of 500 rows.
- Logging of tool calls and execution results.
- Limited retries for temporary API errors.
- Model request limits.

## Installation

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create an environment configuration file:

```bash
cp .env.example .env
```

Add your OpenRouter API key to `.env`:

```env
OPENROUTER_API_KEY=your_api_key_here
```

Initialize the database:

```bash
python seed_data.py
```

## Usage

Start the agent:

```bash
python main.py
```

Example questions:

- How many customers are in the database?
- What is the total revenue from completed orders?
- Which product has the highest quantity sold?
- How many customers have never placed an order?

Type `exit` to stop the application.

## Evaluation

Run deterministic tests:

```bash
python -m pytest tests/ -v
```

Run agent evaluation:

```bash
python evaluate.py
```

Run LLM-based evaluation of the saved improved answers:

```bash
python judge.py
```

## Evaluation Results

| Evaluation Method | Result |
|---|---:|
| Baseline Agent Evaluation | 10/12 (83.3%) |
| Improved Agent - Strict Review | 11/12 (91.7%) |
| LLM Judge | 12/12 (100%) |
| Tools and Guardrails Tests | 20/20 (100%) |
| Failure Handling Tests | 11/11 (100%) |
| Total Deterministic Tests | 31/31 (100%) |

Evaluation files:

- `evaluation_baseline.json`
- `evaluation_improved.json`
- `evaluation_results.json`
- `judge_results.json`

## Limitations

- LLM responses are not fully deterministic.
- OpenRouter may select different free models.
- API availability and rate limits may affect execution.
- The agent may introduce unsupported information,
  such as currency symbols.
- The LLM judge may overlook incorrect information.
- Passing security tests does not guarantee absolute security.
- The database contains synthetic data.

## Conclusion

The project demonstrates how LLM-based reasoning can be
combined with deterministic SQL validation, database tools,
security restrictions and multiple evaluation methods.