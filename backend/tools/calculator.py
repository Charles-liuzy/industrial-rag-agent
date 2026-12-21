"""安全的基础工程计算器。

基于 AST 白名单解析，只支持四则运算、幂、括号与常见数学函数，
绝不使用 eval 执行任意代码。支持中文单位换算辅助。
"""
import ast
import logging
import math
import operator

from langchain_core.tools import tool
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class CalculatorInput(BaseModel):
    expression: str = Field(description="数学表达式，例如 (220*10*0.85)/1000 或 sqrt(3)*380*16*0.9/1000")


_ALLOWED_BINOPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
}
_ALLOWED_UNARY = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}
_ALLOWED_FUNCS = {
    "sqrt": math.sqrt,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "log": math.log,
    "log10": math.log10,
    "exp": math.exp,
    "abs": abs,
    "round": round,
    "pi": math.pi,
    "e": math.e,
}
_MAX_RESULT_ABS = 1e15


def _eval_node(node: ast.AST) -> float:
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)
    if isinstance(node, ast.Constant):
        if isinstance(node.value, (int, float)):
            return float(node.value)
        raise ValueError("不支持的常量")
    if isinstance(node, ast.BinOp) and type(node.op) in _ALLOWED_BINOPS:
        left = _eval_node(node.left)
        right = _eval_node(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 100:
            raise ValueError("指数过大")
        return _ALLOWED_BINOPS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _ALLOWED_UNARY:
        return _ALLOWED_UNARY[type(node.op)](_eval_node(node.operand))
    if isinstance(node, ast.Name) and node.id in _ALLOWED_FUNCS:
        val = _ALLOWED_FUNCS[node.id]
        return val if isinstance(val, (int, float)) else 0.0  # 常量如 pi/e
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        func = _ALLOWED_FUNCS.get(node.func.id)
        if func is None or not callable(func) or node.keywords:
            raise ValueError(f"不允许的函数: {node.func.id}")
        if len(node.args) > 3:
            raise ValueError("函数参数过多")
        args = [_eval_node(a) for a in node.args]
        return float(func(*args))
    raise ValueError("表达式包含不允许的语法")


def safe_calculate(expression: str) -> float:
    """安全计算表达式，返回数值结果。"""
    cleaned = expression.strip().replace("^", "**")
    if len(cleaned) > 500:
        raise ValueError("表达式过长")
    tree = ast.parse(cleaned, mode="eval")
    result = _eval_node(tree)
    if not math.isfinite(result) or abs(result) > _MAX_RESULT_ABS:
        raise ValueError("计算结果超出有效范围")
    return result


@tool("calculate_tool", args_schema=CalculatorInput, description=(
    "执行基础数学/工程计算，包括功率、电流、电压相关计算与单位换算。"
    "输入为数学表达式，支持 + - * / ** 括号及 sqrt/sin/cos/log/abs 等函数。"
    "例如: (380*16*sqrt(3)*0.9)/1000 计算三相电机输出功率(kW)。"
))
def calculate_tool(expression: str) -> str:
    try:
        result = safe_calculate(expression)
        return f"计算结果: {result:.6g}\n表达式: {expression}"
    except (ValueError, SyntaxError, ZeroDivisionError, OverflowError) as exc:
        return f"计算失败: {exc}"
    except Exception as exc:  # 防御
        logger.warning("计算器异常: %s", exc)
        return f"计算失败: {type(exc).__name__}"
