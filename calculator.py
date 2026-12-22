"""Bounded exact-arithmetic interpreter. No eval/exec, imports, or external access."""
import ast, operator, re
from fractions import Fraction
from decimal import Decimal, localcontext
class CalculationError(ValueError):pass
OPS={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv,ast.FloorDiv:operator.floordiv,ast.Mod:operator.mod}

def run(source):
    if not isinstance(source,str) or len(source)>1000:raise CalculationError("Use at most 1000 characters.")
    try: tree=ast.parse(source.strip(),mode="exec")
    except (SyntaxError,ValueError,RecursionError):raise CalculationError("Use numeric Python expressions, assignments or print(expression).") from None
    if len(list(ast.walk(tree)))>180 or len(tree.body)>20:raise CalculationError("Calculation is too complex.")
    variables={};output=[]
    def bound(x):
        x=Fraction(x)
        if x.numerator.bit_length()>1024 or x.denominator.bit_length()>1024:raise CalculationError("Numeric result is too large.")
        return x
    def value(n):
        if isinstance(n,ast.Constant) and type(n.value) in (int,float):
            return bound(Fraction(str(n.value)))
        if isinstance(n,ast.Name) and n.id in variables:return variables[n.id]
        if isinstance(n,ast.UnaryOp) and type(n.op) in (ast.UAdd,ast.USub):
            return bound(value(n.operand)*(1 if isinstance(n.op,ast.UAdd) else -1))
        if isinstance(n,ast.BinOp):
            a,b=value(n.left),value(n.right)
            if isinstance(n.op,ast.Pow):
                if b.denominator!=1 or abs(b)>64:raise CalculationError("Exponent must be an integer between -64 and 64.")
                return bound(a**int(b))
            if type(n.op) in OPS:return bound(OPS[type(n.op)](a,b))
        raise CalculationError("Only numeric arithmetic and assigned variables are supported. No imports, arbitrary calls or other Python code.")
    def display(x):
        if x.denominator==1:return str(x.numerator)
        with localcontext() as ctx:
            ctx.prec=18
            decimal=Decimal(x.numerator)/Decimal(x.denominator)
        return f"{x.numerator}/{x.denominator} (approximately {decimal})"
    try:
        for stmt in tree.body:
            if isinstance(stmt,ast.Assign) and len(stmt.targets)==1 and isinstance(stmt.targets[0],ast.Name) and re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_]{0,30}",stmt.targets[0].id) and stmt.targets[0].id!="print":
                variables[stmt.targets[0].id]=value(stmt.value)
            elif isinstance(stmt,ast.Expr):
                n=stmt.value
                if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=="print" and len(n.args)==1 and not n.keywords:n=n.args[0]
                output.append(display(value(n)))
            else:raise CalculationError("Only arithmetic, variable assignment and print(expression) are supported.")
        if not output:raise CalculationError("Add a final expression or print(expression) to show the result.")
        return "\n".join(output)
    except (ZeroDivisionError,OverflowError,ValueError) as e:
        if isinstance(e,CalculationError):raise
        raise CalculationError("Invalid numerical operation (for example division by zero).") from None
