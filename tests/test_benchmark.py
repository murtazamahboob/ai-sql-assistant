from sqlassist.benchmark import QUESTIONS, run_benchmark
from sqlassist.explain import explain
from sqlassist.parser import parse


def test_benchmark_is_24_questions_all_passing():
    report = run_benchmark()
    assert report["total"] == 24
    assert report["passed"] == 24
    assert report["score"] == 1.0


def test_benchmark_questions_are_unique():
    questions = [q for q, _ in QUESTIONS]
    assert len(set(questions)) == len(questions)


def test_explain_names_table_filters_and_assumptions():
    result = parse("What is the total revenue?")
    text = explain(result, "What is the total revenue?")
    assert "SELECT SUM(total)" in text
    assert "orders" in text
    assert "cancelled" in text
    assert "Confidence: 0.95" in text


def test_explain_of_unknown_question_says_so():
    result = parse("What is the meaning of life?")
    assert "can't answer" in explain(result, "What is the meaning of life?")
