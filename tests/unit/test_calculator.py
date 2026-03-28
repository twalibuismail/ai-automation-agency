"""Unit tests for the calculator builtin tool."""

import pytest

from agency.tools.builtins.calculator import CalculatorInput, _calculate


async def test_basic_addition():
    result = await _calculate(CalculatorInput(expression="2 + 2"))
    assert result == "4"


async def test_multiplication():
    result = await _calculate(CalculatorInput(expression="6 * 7"))
    assert result == "42"


async def test_power():
    result = await _calculate(CalculatorInput(expression="2 ** 10"))
    assert result == "1024"


async def test_float_result():
    result = await _calculate(CalculatorInput(expression="10 / 3"))
    assert "3.3" in result


async def test_integer_result_no_decimal():
    """Whole-number floats should be returned as integers."""
    result = await _calculate(CalculatorInput(expression="9 / 3"))
    assert result == "3"


async def test_complex_expression():
    result = await _calculate(CalculatorInput(expression="(10 + 5) * 2 - 3"))
    assert result == "27"


async def test_invalid_expression_returns_error():
    result = await _calculate(CalculatorInput(expression="import os"))
    assert "Error" in result


async def test_division_by_zero_returns_error():
    result = await _calculate(CalculatorInput(expression="1 / 0"))
    assert "Error" in result or result == "inf"
