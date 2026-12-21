"""安全计算器单元测试。"""
import pytest

from backend.tools.calculator import safe_calculate


def test_basic_arithmetic():
    assert safe_calculate("1+2*3") == 7
    assert safe_calculate("(1+2)*3") == 9
    assert safe_calculate("10/4") == 2.5


def test_power_and_functions():
    assert safe_calculate("2**10") == 1024
    assert safe_calculate("sqrt(144)") == 12
    assert safe_calculate("abs(-5)") == 5


def test_engineering_formula():
    # 三相功率 P = sqrt(3) * U * I * cosφ / 1000 (kW)
    result = safe_calculate("sqrt(3)*380*16*0.9/1000")
    assert 9 < result < 10


def test_rejects_eval_escapes():
    with pytest.raises(ValueError):
        safe_calculate("__import__('os')")
    with pytest.raises(ValueError):
        safe_calculate("open('x')")
    with pytest.raises(ValueError):
        safe_calculate("[1].__class__")
    with pytest.raises((ValueError, SyntaxError)):
        safe_calculate("exec('1')")


def test_rejects_huge():
    with pytest.raises(ValueError):
        safe_calculate("2**1000")
    with pytest.raises(ValueError):
        safe_calculate("x" * 600)
