import sqlite3

import pytest

from sqlassist.cli import cmd_ask, cmd_benchmark, cmd_check, cmd_demo, cmd_explain
from sqlassist.schema import build_db


class Args:
    def __init__(self, **kw):
        self.__dict__.update(kw)


def test_ask_total_revenue_returns_rows(capsys):
    assert cmd_ask(Args(question="What is the total revenue?", explain=False)) == 0
    assert "1253.0" in capsys.readouterr().out


def test_ask_with_explain(capsys):
    assert cmd_ask(Args(question="Top 3 products by revenue",
                        explain=True)) == 0
    out = capsys.readouterr().out
    assert "In plain English" in out
    assert "Mechanical Keyboard" in out


def test_ask_ambiguous_returns_1(capsys):
    assert cmd_ask(Args(question="Who are the top customers?",
                        explain=False)) == 1
    assert "Ambiguous" in capsys.readouterr().out


def test_explain_and_schema(capsys):
    assert cmd_explain(Args(question="List gold customers")) == 0
    assert "customers" in capsys.readouterr().out


def test_benchmark_cli_passes(capsys):
    assert cmd_benchmark(Args()) == 0
    assert "24/24" in capsys.readouterr().out


def test_check_safe_and_unsafe(capsys):
    assert cmd_check(Args(sql="SELECT COUNT(*) FROM customers")) == 0
    assert cmd_check(Args(sql="DELETE FROM customers")) == 1


def test_demo_runs(capsys):
    assert cmd_demo(Args()) == 0
    out = capsys.readouterr().out
    assert "Benchmark: 24/24" in out
    assert "1253.0" in out


def test_generated_sql_actually_runs():
    conn = build_db()
    from sqlassist.parser import parse
    for question, _ in __import__("sqlassist.benchmark",
                                  fromlist=["QUESTIONS"]).QUESTIONS:
        sql = parse(question).sql
        assert sql is not None, question
        conn.execute(sql).fetchall()
    with pytest.raises(sqlite3.Error):
        conn.execute("SELECT * FROM nope").fetchall()
