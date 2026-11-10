"""Small deterministic expression language. No eval, calls, attributes or indexing."""
import ast
import math
from functools import lru_cache


@lru_cache(maxsize=128)
def expression(source):
    if not isinstance(source,str) or not 0<len(source)<=160:
        raise ValueError("De scoreformule mag maximaal 160 tekens bevatten.")
    try: node=ast.parse(source,mode="eval")
    except SyntaxError as exc:raise ValueError("Ongeldige scoreformule.") from exc
    allowed=(ast.Expression,ast.Name,ast.Load,ast.Add,ast.Sub,ast.Mult,ast.USub,ast.BinOp,ast.UnaryOp,ast.Constant)
    nodes=list(ast.walk(node))
    if len(nodes)>48 or any(not isinstance(v,allowed) for v in nodes):
        raise ValueError("Gebruik uitsluitend variabelen, getallen, +, - en * (maximaal 48 onderdelen).")
    for v in nodes:
        if isinstance(v,ast.Name) and v.id not in ("afstand","dekking","dx","dz","drone"):
            raise ValueError("Onbekende variabele in de score.")
        if isinstance(v,ast.Constant) and (type(v.value) not in (float,int) or not -1000<=v.value<=1000):
            raise ValueError("Ongeldige constante in de score.")
    return node.body


def score(source,values):
    def visit(node):
        if isinstance(node,ast.Name):return values[node.id]
        if isinstance(node,ast.Constant):return node.value
        if isinstance(node,ast.UnaryOp):return -visit(node.operand)
        a,b=visit(node.left),visit(node.right)
        if isinstance(node.op,ast.Add):return a+b
        if isinstance(node.op,ast.Sub):return a-b
        return a*b
    result=visit(expression(source))
    if not math.isfinite(result):raise ValueError("De algoritmescore is niet eindig.")
    return result

