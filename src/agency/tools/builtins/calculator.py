"""Calculator tool — safely evaluate mathematical expressions.

Uses Python's ast module to evaluate arithmetic without executing
arbitrary code (unlike bare eval).

Supports: +, -, *, /, //, %, **, unary minus, parentheses.
"""

import ast
import operator
from typing import Any

from pydantic import BaseModel, Field

from agency.tools.definition import ToolDefinition

# Allowed operators
_OPERATORS: dict[type, Any] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
}


def _safe_eval(node: ast.expr) -> float:
    """Recursively evaluate an AST node using only allowed operations."""
    match node:
        case ast.Constant(value=v) if isinstance(v, int | float):
            return float(v)
        case ast.BinOp(left=left, op=op, right=right) if type(op) in _OPERATORS:
            return _OPERATORS[type(op)](_safe_eval(left), _safe_eval(right))
        case ast.UnaryOp(op=op, operand=operand) if type(op) in _OPERATORS:
            return _OPERATORS[type(op)](_safe_eval(operand))
        case _:
            raise ValueError(f"Unsupported expression: {ast.dump(node)}")


class CalculatorInput(BaseModel):
    expression: str = Field(
        description=(
            "A mathematical expression to evaluate. "
            "Examples: '2 + 2', '10 * (3 + 4)', '2 ** 8', '100 / 3'"
        )
    )


async def _calculate(inp: CalculatorInput) -> str:
    try:
        tree = ast.parse(inp.expression, mode="eval")
        result = _safe_eval(tree.body)
        # Return integer representation if the result is a whole number
        if result == int(result):
            return str(int(result))
        return str(result)
    except Exception as exc:
        return f"Error: {exc}"


calculator_tool = ToolDefinition(
    name="calculator",
    description=(
        "Evaluate a mathematical expression and return the numeric result. "
        "Use this for any arithmetic, including large numbers or complex expressions."
    ),
    input_model=CalculatorInput,
    handler=_calculate,
)
