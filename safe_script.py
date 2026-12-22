"""Deliberately limited Python AST interpreter for cloud and local use.

This is not CPython execution. No imports, attributes, user functions,
filesystem/network/process operations, dynamic evaluation, or arbitrary objects.
"""
import ast,math,operator,re

class ScriptError(ValueError):pass
LIMIT_TEXT=4096
LIMIT_ITEMS=500
LIMIT_STEPS=8000
LIMIT_OUTPUT=16*1024
NUM=(int,float)
OPS={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,
     ast.Div:operator.truediv,ast.FloorDiv:operator.floordiv,ast.Mod:operator.mod,
     ast.Pow:operator.pow}
CMP={ast.Eq:operator.eq,ast.NotEq:operator.ne,ast.Lt:operator.lt,ast.LtE:operator.le,
     ast.Gt:operator.gt,ast.GtE:operator.ge}
CALLS={"print","range","len","str","int","float","abs","sum","min","max","round"}
NODES=(ast.Module,ast.Assign,ast.AugAssign,ast.Expr,ast.For,ast.If,ast.Pass,
       ast.Constant,ast.Name,ast.Load,ast.Store,ast.List,ast.Tuple,ast.Subscript,
       ast.BinOp,ast.UnaryOp,ast.BoolOp,ast.Compare,ast.Call,ast.JoinedStr,ast.FormattedValue,
       ast.Add,ast.Sub,ast.Mult,ast.Div,ast.FloorDiv,ast.Mod,ast.Pow,
       ast.UAdd,ast.USub,ast.Not,ast.And,ast.Or,ast.Eq,ast.NotEq,ast.Lt,ast.LtE,ast.Gt,ast.GtE,ast.In,ast.NotIn)

def run(source):
    if not isinstance(source,str) or len(source)>16000:raise ScriptError("Safe Python accepts at most 16,000 characters.")
    try:tree=ast.parse(source,mode="exec")
    except (SyntaxError,ValueError,RecursionError,MemoryError):raise ScriptError("Invalid or overly complex Python syntax.") from None
    nodes=list(ast.walk(tree))
    if len(nodes)>800:raise ScriptError("Program is too complex for the safe interpreter.")
    for n in nodes:
        if not isinstance(n,NODES):raise ScriptError("Unsupported in Safe Python: "+type(n).__name__+". Use isolated local Docker for full Python.")
        if isinstance(n,ast.Call) and (not isinstance(n.func,ast.Name) or n.func.id not in CALLS or n.keywords):
            raise ScriptError("Only print, range, len, str, int, float, abs, sum, min, max and round are available.")
        if isinstance(n,ast.Name) and not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,31}",n.id):raise ScriptError("Unsupported variable name.")
    variables={};output=[];used=0;steps=0
    def tick():
        nonlocal steps
        steps+=1
        if steps>LIMIT_STEPS:raise ScriptError("Safe Python operation limit reached.")
    def bound(v):
        if type(v) is int and v.bit_length()<=256:return v
        if type(v) is float and math.isfinite(v) and abs(v)<=1e100:return v
        if type(v) is str and len(v)<=LIMIT_TEXT:return v
        if v is None or type(v) is bool:return v
        if type(v) is list and len(v)<=LIMIT_ITEMS and all(type(x) in (str,int,float,bool,type(None)) for x in v):
            # Bound aggregate text, not just individual list elements.
            if sum(len(str(x)) for x in v)>LIMIT_OUTPUT:raise ScriptError("Collection is too large.")
            return v
        raise ScriptError("Unsupported or oversized value.")
    def display(v):
        s=str(v)
        if len(s)>LIMIT_OUTPUT:raise ScriptError("Result is too large.")
        return s
    def binary(op,a,b):
        tick();kind=type(op)
        if kind is ast.Add and type(a) is type(b) and type(a) in (str,list):
            if len(a)+len(b)>(LIMIT_TEXT if type(a) is str else LIMIT_ITEMS):raise ScriptError("Concatenation too large.")
            return bound(a+b)
        if kind is ast.Mult and ((type(a) is str and type(b) is int) or (type(b) is str and type(a) is int)):
            text,count=(a,b) if type(a) is str else (b,a)
            if abs(count)>LIMIT_TEXT or len(text)*max(0,count)>LIMIT_TEXT:raise ScriptError("String repetition too large.")
            return bound(text*count)
        if type(a) not in NUM or type(b) not in NUM:raise ScriptError("Operation requires numbers or supported strings.")
        if kind is ast.Pow and (type(b) is not int or abs(b)>32):raise ScriptError("Exponent must be an integer from -32 to 32.")
        return bound(OPS[kind](a,b))
    def evaluate(n):
        tick()
        if isinstance(n,ast.Constant):return bound(n.value)
        if isinstance(n,ast.Name):
            if n.id not in variables:raise ScriptError("Unknown variable: "+n.id)
            return variables[n.id]
        if isinstance(n,(ast.List,ast.Tuple)):return bound([evaluate(x) for x in n.elts])
        if isinstance(n,ast.BinOp):return binary(n.op,evaluate(n.left),evaluate(n.right))
        if isinstance(n,ast.UnaryOp):
            x=evaluate(n.operand)
            if isinstance(n.op,ast.Not):return not x
            if type(x) not in NUM:raise ScriptError("Unary operation requires a number.")
            return bound(x if isinstance(n.op,ast.UAdd) else -x)
        if isinstance(n,ast.BoolOp):
            result=evaluate(n.values[0])
            for x in n.values[1:]:
                if isinstance(n.op,ast.And) and not result or isinstance(n.op,ast.Or) and result:break
                result=evaluate(x)
            return result
        if isinstance(n,ast.Compare):
            a=evaluate(n.left)
            for op,right in zip(n.ops,n.comparators):
                b=evaluate(right)
                if isinstance(op,(ast.In,ast.NotIn)):
                    if type(b) not in (str,list):raise ScriptError("Membership requires text or a list.")
                    ok=a in b
                    if isinstance(op,ast.NotIn):ok=not ok
                else:ok=CMP[type(op)](a,b)
                if not ok:return False
                a=b
            return True
        if isinstance(n,ast.Subscript):
            a,b=evaluate(n.value),evaluate(n.slice)
            if type(a) not in (list,str) or type(b) is not int:raise ScriptError("Only integer indexing of text and lists is supported.")
            return bound(a[b])
        if isinstance(n,ast.JoinedStr):
            parts=[]
            for x in n.values:
                if isinstance(x,ast.FormattedValue):
                    if x.conversion!=-1 or x.format_spec is not None:raise ScriptError("Only simple f-string placeholders are supported.")
                    parts.append(display(evaluate(x.value)))
                else:parts.append(display(evaluate(x)))
                if sum(map(len,parts))>LIMIT_TEXT:raise ScriptError("Formatted text too large.")
            return bound("".join(parts))
        if isinstance(n,ast.Call):
            args=[evaluate(x) for x in n.args];name=n.func.id
            if name=="range":
                if not 1<=len(args)<=3 or any(type(x) is not int for x in args):raise ScriptError("range takes one to three integers.")
                r=range(*args)
                if len(r)>LIMIT_ITEMS:raise ScriptError("Loop range exceeds 500 items.")
                return bound(list(r))
            if name=="print":raise ScriptError("Use print as a standalone statement.")
            if name in {"len","str","int","float","abs","sum"} and len(args)!=1:raise ScriptError(name+" requires one argument.")
            if name in {"min","max"} and not 1<=len(args)<=10:raise ScriptError("Use one to ten arguments.")
            if name=="round" and (not 1<=len(args)<=2 or len(args)==2 and (type(args[1]) is not int or abs(args[1])>20)):raise ScriptError("round requires a number and optional precision -20 to 20.")
            fn={"len":len,"str":str,"int":int,"float":float,"abs":abs,"sum":sum,"min":min,"max":max,"round":round}[name]
            return bound(fn(*args))
        raise ScriptError("Unsupported expression.")
    def assign(n,v):
        if not isinstance(n,ast.Name) or n.id in CALLS:raise ScriptError("Assign to a simple variable, not a built-in or object.")
        if n.id not in variables and len(variables)>=64:raise ScriptError("Too many variables.")
        variables[n.id]=bound(v)
    def block(stmts):
        nonlocal used
        for s in stmts:
            tick()
            if isinstance(s,ast.Assign) and len(s.targets)==1:assign(s.targets[0],evaluate(s.value))
            elif isinstance(s,ast.AugAssign) and isinstance(s.target,ast.Name):assign(s.target,binary(s.op,evaluate(s.target),evaluate(s.value)))
            elif isinstance(s,ast.Expr):
                if isinstance(s.value,ast.Call) and s.value.func.id=="print":
                    text=" ".join(display(evaluate(x)) for x in s.value.args)+"\n"
                    used+=len(text.encode("utf-8"))
                    if used>LIMIT_OUTPUT:raise ScriptError("Safe Python output limit reached.")
                    output.append(text)
                else:evaluate(s.value)
            elif isinstance(s,ast.For) and not s.orelse:
                items=evaluate(s.iter)
                if type(items) not in (str,list) or len(items)>LIMIT_ITEMS:raise ScriptError("Use a bounded range, list, or short text for loops.")
                for v in items:
                    tick();assign(s.target,v);block(s.body)
            elif isinstance(s,ast.If):block(s.body if evaluate(s.test) else s.orelse)
            elif isinstance(s,ast.Pass):pass
            else:raise ScriptError("Unsupported statement.")
    try:block(tree.body)
    except ScriptError:raise
    except (ValueError,TypeError,ArithmeticError,IndexError,KeyError,RecursionError,MemoryError):raise ScriptError("Invalid or oversized operation.") from None
    return "".join(output)
