"""Narrow, reviewable ranking-code improvement surface. No general host execution."""
import ast, math
from functools import lru_cache
from .config import DATA
DEFAULT="def rank_score(matches, length):\n    return matches * 10 + length / 10000\n"
ACTIVE=DATA/"ranking.py"
ALLOWED=(ast.Module,ast.FunctionDef,ast.arguments,ast.arg,ast.Return,ast.BinOp,ast.UnaryOp,
         ast.Name,ast.Load,ast.Constant,ast.Add,ast.Sub,ast.Mult,ast.Div,ast.USub,ast.UAdd)
@lru_cache(maxsize=32)
def validate(source):
    if len(source)>1000: raise ValueError("Source exceeds 1000 characters")
    try: t=ast.parse(source)
    except SyntaxError as e: raise ValueError("Invalid ranking syntax") from e
    if len(t.body)!=1 or not isinstance(t.body[0],ast.FunctionDef): raise ValueError("One function required")
    f=t.body[0]
    if f.name!="rank_score" or [x.arg for x in f.args.args]!=["matches","length"] or f.decorator_list or f.returns or f.args.defaults or f.args.kw_defaults or f.args.kwarg or f.args.vararg or f.args.posonlyargs or f.args.kwonlyargs or len(f.body)!=1 or not isinstance(f.body[0],ast.Return):
        raise ValueError("Only rank_score(matches, length) with one return is allowed")
    nodes=list(ast.walk(t))
    if len(nodes)>80: raise ValueError("Ranking expression too complex")
    for n in nodes:
        if not isinstance(n,ALLOWED): raise ValueError("Disallowed syntax: "+type(n).__name__)
        if isinstance(n,ast.Name) and n.id not in {"matches","length"}: raise ValueError("Unexpected name")
        if isinstance(n,ast.arg) and n.annotation: raise ValueError("Annotations forbidden")
        if isinstance(n,ast.Constant) and (type(n.value) not in (int,float) or not math.isfinite(n.value) or abs(n.value)>10000): raise ValueError("Invalid constant")
    # Interpret a closed arithmetic grammar; generated text is never executed as Python.
    # Bound intermediate work as well as final output. No calls, imports, I/O, or loops.
    expression=f.body[0].value
    def evaluate(node,matches,length):
        if isinstance(node,ast.Constant): value=float(node.value)
        elif isinstance(node,ast.Name): value=matches if node.id=="matches" else length
        elif isinstance(node,ast.UnaryOp):
            value=evaluate(node.operand,matches,length)
            if isinstance(node.op,ast.USub):value=-value
        elif isinstance(node,ast.BinOp):
            a=evaluate(node.left,matches,length);b=evaluate(node.right,matches,length)
            if isinstance(node.op,ast.Add):value=a+b
            elif isinstance(node.op,ast.Sub):value=a-b
            elif isinstance(node.op,ast.Mult):value=a*b
            elif isinstance(node.op,ast.Div):value=a/b
            else:raise ValueError("Unsupported operator")
        else:raise ValueError("Unsupported expression")
        if not math.isfinite(value) or abs(value)>1e12:raise ValueError("Unbounded intermediate")
        return value
    def fn(matches,length):
        if type(matches) not in (int,float) or type(length) not in (int,float):raise ValueError("Numeric inputs only")
        try:return evaluate(expression,matches,length)
        except ArithmeticError:raise ValueError("Invalid arithmetic") from None
    for length in (0,1,100,1000,10000):
        prev=-math.inf
        for matches in range(0,51):
            v=fn(matches,length)
            if not math.isfinite(v) or abs(v)>1e8 or v<prev: raise ValueError("Ranking must be finite, bounded, monotonic")
            prev=v
    return fn
def source(): return ACTIVE.read_text() if ACTIVE.exists() else DEFAULT
def score(matches,length):
    try:
        value=validate(source())(matches,length)
        if math.isfinite(value) and abs(value)<1e8: return value
    except Exception: pass
    return matches*10+length/10000
