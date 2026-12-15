"""Tests for src/code_metrics.py (C/C++ function metrics used by the demo)."""
import pytest

from src.code_metrics import extract_metrics

ADD = "int add(int a, int b) {\n  return a + b;\n}"


def test_simple_function_baseline():
    m = extract_metrics(ADD)
    assert m["CYCLOMATIC_COMPLEXITY"] == 1
    assert m["LOC_TOTAL"] == 3
    assert m["LOC_EXECUTABLE"] == 1


@pytest.mark.parametrize("code, expected", [
    ("int g(int x){\n if(x>0){return 1;} else if(x<0){return -1;} else {return 0;}\n}", 3),
    ("int g(int x){ switch(x){ case 1: return 1; case 2: return 2; default: return 0; } }", 3),
    ("int g(int a, int b){\n  if (a && b) return 1;\n  return 0;\n}", 3),
    ("int g(int a, int b){\n  return a > 0 && b > 0 ? 1 : 0;\n}", 3),
])
def test_cyclomatic_complexity_counts_real_decisions(code, expected):
    assert extract_metrics(code)["CYCLOMATIC_COMPLEXITY"] == expected


@pytest.mark.parametrize("code", [
    "void f(std::string&& s, int&& x) {\n  use(s);\n}",
    "template <typename T>\nvoid f(std::vector<T>&& v) {\n  use(v);\n}",
    "void f(int x) {\n  auto&& r = get(x);\n  use(r);\n}",
    "void f(std::vector<int> v) {\n  for (auto&& e : v) use(e);\n}",
    "void f(int x) {\n  std::string&& s = make(x);\n  use(s);\n}",
])
def test_rvalue_references_are_not_decisions(code):
    # Only the range-for loop adds a decision; '&&' as a reference never does.
    expected = 2 if "for (" in code else 1
    assert extract_metrics(code)["CYCLOMATIC_COMPLEXITY"] == expected


def test_lines_outside_the_function_are_ignored():
    code = ("#include <stdio.h>\n#include <stdlib.h>\n\n/* header comment */\n"
            "static int counter = 0;\n\n" + ADD + "\n\n// trailing\n")
    m = extract_metrics(code)
    base = extract_metrics(ADD)
    for key in ("LOC_TOTAL", "LOC_BLANK", "LOC_COMMENTS", "LOC_CODE_AND_COMMENT",
                "LOC_EXECUTABLE", "NUM_OPERATORS", "NUM_OPERANDS", "HALSTEAD_VOLUME"):
        assert m[key] == base[key], key


def test_comments_and_blank_lines_inside_the_function_are_counted():
    code = "int add(int a, int b) {\n  // sum\n\n  return a + b; /* done */\n}"
    m = extract_metrics(code)
    assert m["LOC_TOTAL"] == 5
    assert m["LOC_BLANK"] == 1
    assert m["LOC_COMMENTS"] == 1
    assert m["LOC_CODE_AND_COMMENT"] == 1


def test_template_line_belongs_to_the_function():
    code = "template <typename T>\nT id(T x) {\n  return x;\n}"
    assert extract_metrics(code)["LOC_TOTAL"] == 4


@pytest.mark.parametrize("code", [
    "auto f(int a) -> int {\n  return a;\n}",
    "auto f(int a) const noexcept -> std::vector<int> {\n  return {a};\n}",
    "auto Foo::bar() -> decltype(x) {\n  return x;\n}",
])
def test_trailing_return_type_is_a_function(code):
    assert extract_metrics(code)["CYCLOMATIC_COMPLEXITY"] == 1


@pytest.mark.parametrize("code", [
    "int A::get() const override {\n  return v;\n}",
    "A::A(int x) : x_(x), y_(0) {\n  init();\n}",
    "bool operator==(const A& o) const {\n  return v == o.v;\n}",
    "struct S {\n  int f() { return 1; }\n};",
])
def test_other_function_forms_are_accepted(code):
    extract_metrics(code)


@pytest.mark.parametrize("code", [
    "if (x) {\n  y = 1;\n}",
    "while (x) {\n  x--;\n}",
    "for (int i = 0; i < n; i++) {\n  s += i;\n}",
    "switch (x) {\n  case 1: y = 1;\n}",
])
def test_bare_statement_without_signature_is_rejected(code):
    with pytest.raises(ValueError, match="No se encontró"):
        extract_metrics(code)


def test_two_functions_are_rejected():
    with pytest.raises(ValueError, match="2 funciones"):
        extract_metrics(ADD + "\n" + ADD.replace("add", "add2"))


def test_unclosed_function_is_rejected():
    with pytest.raises(ValueError, match="Faltan llaves"):
        extract_metrics("int f() {\n  return 1;\n")
