'''
Cilly语言解释器 - 图形化界面版本
基于tkinter实现，支持代码编辑、运行、turtle绘图
'''

import tkinter as tk
from tkinter import ttk, scrolledtext, filedialog, messagebox
import turtle
import random
import threading
import sys
import io

# ==================== 错误处理 ====================
def error(src, msg):
    raise Exception(f'[{src}]: {msg}')

# ==================== 词法分析器 ====================
def mk_token(typ, val=None):
    return [typ, val]

def tk_tag(t):
    return t[0]

def tk_val(t):
    return t[1]

def cilly_lexer(prog):
    def err(msg):
        error('cilly lexer', msg)
        
    keywords = ['print', 'if', 'else', 'while', 'continue', 'break', 
                'fun', 'return', 'var', 'true', 'false', 'null']
    
    operator1s = ['(', ')', '{', '}', '[', ']', ';', ',', '?', ':', '+', '-', '*', '/', '.']
    
    operator2s = {
        '=': '=',
        '!': '=',
        '>': '=',
        '<': '=',
        '&': '&',
        '|': '|'
    }
    
    tokens = []
    state = {'pos': -1, 'cur': None}
    
    def peek():
        return state['cur']
    
    def next():
        old = state['cur']
        state['pos'] += 1
        if state['pos'] >= len(prog):
            state['cur'] = 'EOF'
        else:
            state['cur'] = prog[state['pos']]
        return old
    
    def match(c):
        if peek() != c:
            err(f'期望输入字符{c}，实际为{peek()}')
        return next()
    
    def look_ahead():
        idx = state['pos'] + 1
        if idx >= len(prog):
            return 'EOF'
        return prog[idx]
    
    next()
    
    def program():
        while peek() != 'EOF':
            t = token()
            if t is None:
                break
            tokens.append(t)
        return tokens
    
    def token():
        skip_whitespace()
        c = peek()
        
        if c == 'EOF':
            return None
        
        if is_digit(c):
            return num()
        elif c == '"':
            return string()
        elif is_alpha_(c):
            return id()
        elif c in operator1s:
            next()
            return mk_token(c)
        elif c in operator2s:
            next()
            if peek() == operator2s[c]:
                c2 = next()
                return mk_token(c + c2)
            else:
                return mk_token(c)
        else:
            err(f'非法字符: {c}')
        
    def skip_whitespace():
        while peek() != 'EOF':
            if peek() in [' ', '\t', '\r', '\n']:
                next()
            elif peek() == '/' and look_ahead() == '/':
                while peek() != 'EOF' and peek() != '\n':
                    next()
            else:
                break
            
    def is_digit(c):
        return c >= '0' and c <= '9'
    
    def num():
        r = '' + next()
        while is_digit(peek()):
            r = r + next()
            
        if peek() == '.':
            r = r + next()
            while is_digit(peek()):
                r = r + next()
                
        if '.' in r:
            v = float(r)
        else:
            v = int(r)
            
        return mk_token('num', v)
        
    def string():
        r = ''
        match('"')
        while peek() != 'EOF' and peek() != '"':
            r = r + next()
        match('"')
        return mk_token('str', r)
    
    def is_alpha_(c):
        return c == '_' or (c >= 'a' and c <= 'z') or (c >= 'A' and c <= 'Z')
    
    def id():
        r = '' + next()
        while is_digit(peek()) or is_alpha_(peek()):
            r = r + next()
            
        if r in keywords:
            return mk_token(r)
        else:
            return mk_token('id', r)
        
    return program()

# ==================== 语法分析器 ====================
def mk_token_reader(tokens, err):
    pos = -1
    cur = None
    
    def peek(offset=0):
        idx = pos + offset
        if idx >= len(tokens) or idx < 0:
            return 'EOF'
        return tk_tag(tokens[idx])
    
    def peek_token(offset=0):
        idx = pos + offset
        if idx >= len(tokens) or idx < 0:
            return ['EOF', None]
        return tokens[idx]
    
    def next():
        nonlocal cur, pos
        old = cur
        pos = pos + 1
        if pos >= len(tokens):
            cur = ['EOF']
        else:
            cur = tokens[pos]
        return old
    
    def match(t):
        if peek() != t:
            err(f'期望 {t}, 实际为 {peek()}')
        return next()
    
    next()
    return peek, peek_token, next, match

def cilly_parser(tokens):
    def err(msg):
        error('cilly parser', msg)
        
    peek, peek_token, next, match = mk_token_reader(tokens, err)
    
    def program():
        r = []
        while peek() != 'EOF':
            s = statement()
            r.append(s)
        return ['program', r]
            
    def statement():
        t = peek()
        
        if t == 'print':
            return print_stat()
        elif t == 'var':
            return var_stat()
        elif t == 'if':
            return if_stat()
        elif t == 'while':
            return while_stat()
        elif t == 'break':
            return break_stat()
        elif t == 'continue':
            return continue_stat()
        elif t == 'fun' and peek(1) == 'id':
            return fun_stat()
        elif t == '{':
            return block_stat()
        elif t == 'return':
            return return_stat()
        else:
            return expr_stat()
        
    def break_stat():
        match('break')
        match(';')
        return ['break']
    
    def continue_stat():
        match('continue')
        match(';')
        return ['continue']
    
    def return_stat():
        match('return')
        if peek() != ';':
            e = expr()
        else:
            e = None
        match(';')
        return ['return', e]
    
    def print_stat():
        match('print')
        match('(')
        if peek() != ')':
            args = arg_list()
        else:
            args = []
        match(')')
        match(';')
        return ['print', args]
    
    def arg_list():
        r = []
        r.append(expr())
        while peek() == ',':
            match(',')
            r.append(expr())
        return r
    
    def var_stat():
        match('var')
        var_name = match('id')
        match('=')
        var_val = expr()
        match(';')
        return ['var', var_name, var_val]
    
    def if_stat():
        match('if')
        match('(')
        cond = expr()
        match(')')
        true_stat = statement()
        if peek() == 'else':
            match('else')
            false_stat = statement()
        else:
            false_stat = None
        return ['if', cond, true_stat, false_stat]
    
    def while_stat():
        match('while')
        match('(')
        cond = expr()
        match(')')
        body = statement()
        return ['while', cond, body]
    
    def block_stat():
        match('{')
        r = []
        while peek() != '}':
            r.append(statement())
        match('}')
        return ['block', r]
    
    def fun_stat():
        match('fun')
        name = tk_val(match('id'))
        match('(')
        if peek() == ')':
            params = []
        else:
            params = param_list()
        match(')')
        body = block_stat()
        return ['fun_stat', name, params, body]
        
    def param_list():
        r = [tk_val(match('id'))]
        while peek() == ',':
            match(',')
            r.append(tk_val(match('id')))
        return r
    
    def expr_stat():
        e = expr()
        match(';')
        return ['expr_stat', e]

    def literal_expr(prev_bp=0):
        tag = peek()
        if tag == 'num':
            return ['num', tk_val(next())]
        elif tag == 'str':
            return ['str', tk_val(next())]
        elif tag == 'true':
            next()
            return ['bool', True]
        elif tag == 'false':
            next()
            return ['bool', False]
        elif tag == 'null':
            next()
            return ['null']
        elif tag == 'id':
            return ['id', tk_val(next())]
        err(f'非法常量 {tag}')
    
    def unary_expr(prev_bp=0):
        op = tk_tag(next())
        right = expr(prev_bp)
        return ['unary', op, right]
        
    def binop_expr(left, prev_bp):
        op = tk_tag(next())
        right = expr(prev_bp)
        return ['binop', op, left, right]
    
    def assign_expr(left, prev_bp):
        next()
        right = expr(prev_bp)
        return ['assign', left, right]
        
    def paren_expr(prev_bp):
        match('(')
        e = expr()
        match(')')
        return e
    
    def fun_expr(prev_bp):
        match('fun')
        match('(')
        if peek() == ')':
            params = []
        else:
            params = param_list()
        match(')')
        body = block_stat()
        return ['fun_expr', params, body]
    
    def array_expr(prev_bp):
        match('[')
        elements = []
        if peek() != ']':
            elements.append(expr())
            while peek() == ',':
                match(',')
                elements.append(expr())
        match(']')
        return ['array', elements]
    
    def object_expr(prev_bp):
        match('{')
        pairs = []
        if peek() != '}':
            key = tk_val(match('id'))
            match(':')
            val = expr()
            pairs.append([key, val])
            while peek() == ',':
                match(',')
                if peek() == '}':
                    break
                key = tk_val(match('id'))
                match(':')
                val = expr()
                pairs.append([key, val])
        match('}')
        return ['object', pairs]
    
    prefixes = {
        'num': (100, literal_expr),
        'str': (100, literal_expr),
        'true': (100, literal_expr),
        'false': (100, literal_expr),
        'null': (100, literal_expr),
        'id': (100, literal_expr),
        '(': (100, paren_expr),
        'fun': (90, fun_expr),
        '[': (90, array_expr),
        '{': (90, object_expr),
        '-': (80, unary_expr),
        '!': (80, unary_expr),
    }
    
    def cond_expr(cond, prev_bp):
        match('?')
        e1 = expr(0)
        match(':')
        e2 = expr(0)
        return ['cond', cond, e1, e2]
        
    def call_expr(f, prev_bp):
        match('(')
        if peek() == ')':
            args = []
        else:
            args = arg_list()
        match(')')
        return ['call', f, args]
    
    def index_expr(arr, prev_bp):
        match('[')
        idx = expr()
        match(']')
        return ['index', arr, idx]
    
    def field_expr(obj, prev_bp):
        match('.')
        field = tk_val(match('id'))
        return ['field', obj, field]
        
    infixes = {
        '(': (90, 92, call_expr),
        '[': (90, 92, index_expr),
        '.': (90, 92, field_expr),
        '*': (44, 46, binop_expr),
        '/': (44, 46, binop_expr),
        '+': (40, 42, binop_expr),
        '-': (40, 42, binop_expr),
        '>': (36, 38, binop_expr),
        '>=': (36, 38, binop_expr),
        '<': (36, 38, binop_expr),
        '<=': (36, 38, binop_expr),
        '==': (32, 34, binop_expr),
        '!=': (32, 34, binop_expr),
        '&&': (20, 22, binop_expr),
        '||': (18, 20, binop_expr),
        '?': (10, 12, cond_expr),
        '=': (2, 1, assign_expr),
    }
    
    def get_prefix(op):
        if op not in prefixes:
            err(f'非法前缀 {op}')
        return prefixes[op]
    
    def get_infix(op):
        if op not in infixes:
            return (0, 0, None)
        return infixes[op]
    
    implicit_mul_starters = {'num', 'id', '(', 'fun'}
    
    def implicit_mul_expr(left, prev_bp):
        right = expr(prev_bp)
        return ['binop', '*', left, right]
    
    def expr(prev_bp=0):
        op = peek()
        rbp, parser = get_prefix(op)
        left = parser(rbp)
        
        while peek() != 'EOF':
            op = peek()
            lbp, rbp, parser = get_infix(op)
            
            if parser is None:
                if op in implicit_mul_starters:
                    if 44 >= prev_bp:
                        left = implicit_mul_expr(left, 46)
                        continue
                break
            
            if lbp < prev_bp:
                break
            left = parser(left, rbp)
            
        return left
            
    return program()

# ==================== 解释器 ====================

class BreakException(Exception):
    pass

class ContinueException(Exception):
    pass

class ReturnException(Exception):
    def __init__(self, value):
        self.value = value

class Environment:
    def __init__(self, parent=None):
        self.vars = {}
        self.parent = parent
    
    def define(self, name, value):
        self.vars[name] = value
    
    def get(self, name):
        if name in self.vars:
            return self.vars[name]
        elif self.parent:
            return self.parent.get(name)
        else:
            error('runtime', f'未定义的变量: {name}')
    
    def set(self, name, value):
        if name in self.vars:
            self.vars[name] = value
        elif self.parent:
            self.parent.set(name, value)
        else:
            error('runtime', f'未定义的变量: {name}')
    
    def has(self, name):
        if name in self.vars:
            return True
        elif self.parent:
            return self.parent.has(name)
        return False

class Closure:
    def __init__(self, params, body, env):
        self.params = params
        self.body = body
        self.env = env
    
    def __repr__(self):
        return f'<closure params={self.params}>'

class CillyObject:
    def __init__(self, fields):
        self.fields = fields
    
    def get(self, name):
        if name in self.fields:
            return self.fields[name]
        error('runtime', f'对象没有属性: {name}')
    
    def set(self, name, value):
        self.fields[name] = value
    
    def __repr__(self):
        return f'<object {self.fields}>'

class BuiltinFunction:
    def __init__(self, name, func):
        self.name = name
        self.func = func
    
    def __repr__(self):
        return f'<builtin {self.name}>'

class Interpreter:
    def __init__(self, turtle_canvas=None, output_callback=None):
        self.turtle_canvas = turtle_canvas
        self.output_callback = output_callback
        self.turtle_screen = None
        self.turtle_pen = None
        self.global_env = self.create_global_env()
    
    def create_global_env(self):
        env = Environment()
        interp = self
        
        def builtin_forward(args):
            if interp.turtle_pen:
                interp.turtle_pen.forward(args[0])
            return None
        
        def builtin_backward(args):
            if interp.turtle_pen:
                interp.turtle_pen.backward(args[0])
            return None
        
        def builtin_left(args):
            if interp.turtle_pen:
                interp.turtle_pen.left(args[0])
            return None
        
        def builtin_right(args):
            if interp.turtle_pen:
                interp.turtle_pen.right(args[0])
            return None
        
        def builtin_penup(args):
            if interp.turtle_pen:
                interp.turtle_pen.penup()
            return None
        
        def builtin_pendown(args):
            if interp.turtle_pen:
                interp.turtle_pen.pendown()
            return None
        
        def builtin_color(args):
            if interp.turtle_pen and len(args) >= 1:
                interp.turtle_pen.color(args[0])
            return None
        
        def builtin_move(args):
            if interp.turtle_pen and len(args) >= 2:
                interp.turtle_pen.goto(args[0], args[1])
            return None
        
        def builtin_goto(args):
            if interp.turtle_pen and len(args) >= 2:
                interp.turtle_pen.goto(args[0], args[1])
            return None
        
        def builtin_done(args):
            return None
        
        def builtin_reset(args):
            if interp.turtle_pen:
                interp.turtle_pen.reset()
            return None
        
        def builtin_rand(args):
            if len(args) >= 1:
                return random.randint(0, int(args[0]))
            return random.randint(0, 100)
        
        def builtin_speed(args):
            if interp.turtle_pen and len(args) >= 1:
                interp.turtle_pen.speed(int(args[0]))
            return None
        
        def builtin_setheading(args):
            if interp.turtle_pen and len(args) >= 1:
                interp.turtle_pen.setheading(args[0])
            return None
        
        def builtin_hideturtle(args):
            if interp.turtle_pen:
                interp.turtle_pen.hideturtle()
            return None
        
        def builtin_showturtle(args):
            if interp.turtle_pen:
                interp.turtle_pen.showturtle()
            return None
        
        def builtin_begin_fill(args):
            if interp.turtle_pen:
                interp.turtle_pen.begin_fill()
            return None
        
        def builtin_end_fill(args):
            if interp.turtle_pen:
                interp.turtle_pen.end_fill()
            return None
        
        def builtin_fillcolor(args):
            if interp.turtle_pen and len(args) >= 1:
                interp.turtle_pen.fillcolor(args[0])
            return None
        
        def builtin_pensize(args):
            if interp.turtle_pen and len(args) >= 1:
                interp.turtle_pen.pensize(args[0])
            return None
        
        def builtin_circle(args):
            if interp.turtle_pen and len(args) >= 1:
                interp.turtle_pen.circle(args[0])
            return None
        
        env.define('forward', BuiltinFunction('forward', builtin_forward))
        env.define('backward', BuiltinFunction('backward', builtin_backward))
        env.define('left', BuiltinFunction('left', builtin_left))
        env.define('right', BuiltinFunction('right', builtin_right))
        env.define('penup', BuiltinFunction('penup', builtin_penup))
        env.define('pendown', BuiltinFunction('pendown', builtin_pendown))
        env.define('color', BuiltinFunction('color', builtin_color))
        env.define('move', BuiltinFunction('move', builtin_move))
        env.define('goto', BuiltinFunction('goto', builtin_goto))
        env.define('done', BuiltinFunction('done', builtin_done))
        env.define('reset', BuiltinFunction('reset', builtin_reset))
        env.define('rand', BuiltinFunction('rand', builtin_rand))
        env.define('speed', BuiltinFunction('speed', builtin_speed))
        env.define('setheading', BuiltinFunction('setheading', builtin_setheading))
        env.define('hideturtle', BuiltinFunction('hideturtle', builtin_hideturtle))
        env.define('showturtle', BuiltinFunction('showturtle', builtin_showturtle))
        env.define('begin_fill', BuiltinFunction('begin_fill', builtin_begin_fill))
        env.define('end_fill', BuiltinFunction('end_fill', builtin_end_fill))
        env.define('fillcolor', BuiltinFunction('fillcolor', builtin_fillcolor))
        env.define('pensize', BuiltinFunction('pensize', builtin_pensize))
        env.define('circle', BuiltinFunction('circle', builtin_circle))
        
        return env
    
    def setup_turtle(self, canvas):
        self.turtle_canvas = canvas
        self.turtle_screen = turtle.TurtleScreen(canvas)
        self.turtle_screen.bgcolor("white")
        self.turtle_pen = turtle.RawTurtle(self.turtle_screen)
        self.turtle_pen.speed(0)
    
    def clear_turtle(self):
        if self.turtle_pen:
            self.turtle_pen.clear()
            self.turtle_pen.penup()
            self.turtle_pen.home()
            self.turtle_pen.pendown()
    
    def output(self, *args):
        text = ' '.join(str(a) for a in args)
        if self.output_callback:
            self.output_callback(text + '\n')
        else:
            print(*args)
    
    def run(self, code):
        tokens = cilly_lexer(code)
        ast = cilly_parser(tokens)
        return self.eval_program(ast, self.global_env)
    
    def eval_program(self, node, env):
        _, statements = node
        result = None
        for stmt in statements:
            result = self.eval_statement(stmt, env)
        return result
    
    def eval_statement(self, node, env):
        tag = node[0]
        
        if tag == 'print':
            return self.eval_print(node, env)
        elif tag == 'var':
            return self.eval_var(node, env)
        elif tag == 'if':
            return self.eval_if(node, env)
        elif tag == 'while':
            return self.eval_while(node, env)
        elif tag == 'block':
            return self.eval_block(node, env)
        elif tag == 'fun_stat':
            return self.eval_fun_stat(node, env)
        elif tag == 'return':
            return self.eval_return(node, env)
        elif tag == 'break':
            raise BreakException()
        elif tag == 'continue':
            raise ContinueException()
        elif tag == 'expr_stat':
            return self.eval_expr(node[1], env)
        else:
            error('runtime', f'未知语句类型: {tag}')
    
    def eval_print(self, node, env):
        _, args = node
        values = [self.eval_expr(arg, env) for arg in args]
        self.output(*values)
        return None
    
    def eval_var(self, node, env):
        _, name_token, val_expr = node
        name = tk_val(name_token)
        value = self.eval_expr(val_expr, env)
        env.define(name, value)
        return value
    
    def eval_if(self, node, env):
        _, cond, true_stat, false_stat = node
        cond_val = self.eval_expr(cond, env)
        if self.is_truthy(cond_val):
            return self.eval_statement(true_stat, env)
        elif false_stat:
            return self.eval_statement(false_stat, env)
        return None
    
    def eval_while(self, node, env):
        _, cond, body = node
        result = None
        while self.is_truthy(self.eval_expr(cond, env)):
            try:
                result = self.eval_statement(body, env)
            except BreakException:
                break
            except ContinueException:
                continue
        return result
    
    def eval_block(self, node, env):
        _, statements = node
        block_env = Environment(env)
        result = None
        for stmt in statements:
            result = self.eval_statement(stmt, block_env)
        return result
    
    def eval_fun_stat(self, node, env):
        _, name, params, body = node
        closure = Closure(params, body, env)
        env.define(name, closure)
        return closure
    
    def eval_return(self, node, env):
        _, expr = node
        value = None
        if expr:
            value = self.eval_expr(expr, env)
        raise ReturnException(value)
    
    def eval_expr(self, node, env):
        tag = node[0]
        
        if tag == 'num':
            return node[1]
        elif tag == 'str':
            return node[1]
        elif tag == 'bool':
            return node[1]
        elif tag == 'null':
            return None
        elif tag == 'id':
            return env.get(node[1])
        elif tag == 'binop':
            return self.eval_binop(node, env)
        elif tag == 'unary':
            return self.eval_unary(node, env)
        elif tag == 'assign':
            return self.eval_assign(node, env)
        elif tag == 'call':
            return self.eval_call(node, env)
        elif tag == 'fun_expr':
            _, params, body = node
            return Closure(params, body, env)
        elif tag == 'array':
            _, elements = node
            return [self.eval_expr(e, env) for e in elements]
        elif tag == 'object':
            return self.eval_object(node, env)
        elif tag == 'index':
            return self.eval_index(node, env)
        elif tag == 'field':
            return self.eval_field(node, env)
        elif tag == 'cond':
            _, cond, e1, e2 = node
            if self.is_truthy(self.eval_expr(cond, env)):
                return self.eval_expr(e1, env)
            else:
                return self.eval_expr(e2, env)
        else:
            error('runtime', f'未知表达式类型: {tag}')
    
    def eval_binop(self, node, env):
        _, op, left, right = node
        left_val = self.eval_expr(left, env)
        right_val = self.eval_expr(right, env)
        
        if op == '+':
            return left_val + right_val
        elif op == '-':
            return left_val - right_val
        elif op == '*':
            return left_val * right_val
        elif op == '/':
            return left_val / right_val
        elif op == '>':
            return left_val > right_val
        elif op == '>=':
            return left_val >= right_val
        elif op == '<':
            return left_val < right_val
        elif op == '<=':
            return left_val <= right_val
        elif op == '==':
            return left_val == right_val
        elif op == '!=':
            return left_val != right_val
        elif op == '&&':
            return self.is_truthy(left_val) and self.is_truthy(right_val)
        elif op == '||':
            return self.is_truthy(left_val) or self.is_truthy(right_val)
        else:
            error('runtime', f'未知运算符: {op}')
    
    def eval_unary(self, node, env):
        _, op, expr = node
        val = self.eval_expr(expr, env)
        
        if op == '-':
            return -val
        elif op == '!':
            return not self.is_truthy(val)
        else:
            error('runtime', f'未知一元运算符: {op}')
    
    def eval_assign(self, node, env):
        _, left, right = node
        value = self.eval_expr(right, env)
        
        if left[0] == 'id':
            name = left[1]
            if env.has(name):
                env.set(name, value)
            else:
                env.define(name, value)
        elif left[0] == 'index':
            _, arr_expr, idx_expr = left
            arr = self.eval_expr(arr_expr, env)
            idx = int(self.eval_expr(idx_expr, env))
            arr[idx] = value
        elif left[0] == 'field':
            _, obj_expr, field_name = left
            obj = self.eval_expr(obj_expr, env)
            if isinstance(obj, CillyObject):
                obj.set(field_name, value)
            elif isinstance(obj, dict):
                obj[field_name] = value
            else:
                error('runtime', '不能对非对象设置属性')
        else:
            error('runtime', f'无效的赋值目标: {left[0]}')
        
        return value
    
    def eval_call(self, node, env):
        _, func_expr, args = node
        func = self.eval_expr(func_expr, env)
        arg_values = [self.eval_expr(arg, env) for arg in args]
        
        if isinstance(func, BuiltinFunction):
            return func.func(arg_values)
        elif isinstance(func, Closure):
            call_env = Environment(func.env)
            
            for i, param in enumerate(func.params):
                if i < len(arg_values):
                    call_env.define(param, arg_values[i])
                else:
                    call_env.define(param, None)
            
            try:
                self.eval_statement(func.body, call_env)
                return None
            except ReturnException as ret:
                return ret.value
        else:
            error('runtime', f'{func} 不是一个函数')
    
    def eval_object(self, node, env):
        _, pairs = node
        obj = CillyObject({})
        obj_env = Environment(env)
        
        for key, val_expr in pairs:
            value = self.eval_expr(val_expr, obj_env)
            obj.fields[key] = value
            obj_env.define(key, value)
        
        for key, value in obj.fields.items():
            if isinstance(value, Closure):
                value.env = obj_env
        
        return obj
    
    def eval_index(self, node, env):
        _, arr_expr, idx_expr = node
        arr = self.eval_expr(arr_expr, env)
        idx = int(self.eval_expr(idx_expr, env))
        
        if isinstance(arr, list):
            return arr[idx]
        else:
            error('runtime', '索引操作需要数组')
    
    def eval_field(self, node, env):
        _, obj_expr, field_name = node
        obj = self.eval_expr(obj_expr, env)
        
        if isinstance(obj, CillyObject):
            return obj.get(field_name)
        elif isinstance(obj, dict):
            return obj.get(field_name)
        else:
            error('runtime', f'不能访问 {type(obj)} 的属性')
    
    def is_truthy(self, value):
        if value is None:
            return False
        if value is False:
            return False
        if value == 0:
            return False
        return True

# ==================== 图形界面 ====================

class CillyGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Cilly 语言解释器")
        self.root.geometry("1200x800")
        
        # 设置样式
        style = ttk.Style()
        style.configure("Title.TLabel", font=("微软雅黑", 16, "bold"))
        style.configure("TButton", font=("微软雅黑", 10))
        
        self.setup_ui()
        self.interpreter = Interpreter(output_callback=self.append_output)
        
    def setup_ui(self):
        # 主容器
        main_frame = ttk.Frame(self.root, padding="5")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 标题
        title_label = ttk.Label(main_frame, text="Cilly 语言解释器", style="Title.TLabel")
        title_label.pack(pady=5)
        
        # 工具栏
        toolbar = ttk.Frame(main_frame)
        toolbar.pack(fill=tk.X, pady=5)
        
        ttk.Button(toolbar, text="▶ 运行", command=self.run_code).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="📂 打开文件", command=self.load_file).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="💾 保存", command=self.save_file).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="🗑 清空输出", command=self.clear_output).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="🔄 重置画布", command=self.reset_turtle).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="🔃 重置环境", command=self.reset_env).pack(side=tk.LEFT, padx=2)
        
        # 示例按钮
        ttk.Separator(toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=10)
        ttk.Label(toolbar, text="示例:").pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="闭包", command=lambda: self.load_example('closure')).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="递归", command=lambda: self.load_example('recursion')).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="数组对象", command=lambda: self.load_example('array_object')).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="正方形", command=lambda: self.load_example('square')).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="多边形", command=lambda: self.load_example('polygon')).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="分形树", command=lambda: self.load_example('tree')).pack(side=tk.LEFT, padx=2)
        
        # 内容区域
        content_frame = ttk.PanedWindow(main_frame, orient=tk.HORIZONTAL)
        content_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # 左侧：代码编辑器
        left_frame = ttk.LabelFrame(content_frame, text="代码编辑器", padding="5")
        content_frame.add(left_frame, weight=1)
        
        self.code_editor = scrolledtext.ScrolledText(left_frame, font=("Consolas", 12), wrap=tk.NONE)
        self.code_editor.pack(fill=tk.BOTH, expand=True)
        
        # 右侧面板
        right_frame = ttk.Frame(content_frame)
        content_frame.add(right_frame, weight=1)
        
        # 右上：Turtle画布
        turtle_frame = ttk.LabelFrame(right_frame, text="Turtle 画布", padding="5")
        turtle_frame.pack(fill=tk.BOTH, expand=True)
        
        self.turtle_canvas = tk.Canvas(turtle_frame, width=500, height=400, bg="white")
        self.turtle_canvas.pack(fill=tk.BOTH, expand=True)
        
        # 右下：输出区域
        output_frame = ttk.LabelFrame(right_frame, text="输出", padding="5")
        output_frame.pack(fill=tk.BOTH, expand=True)
        
        self.output_text = scrolledtext.ScrolledText(output_frame, font=("Consolas", 11), height=10, state=tk.DISABLED)
        self.output_text.pack(fill=tk.BOTH, expand=True)
        
        # 状态栏
        self.status_var = tk.StringVar(value="就绪")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var, relief=tk.SUNKEN)
        status_bar.pack(fill=tk.X, pady=2)
        
        # 初始化turtle
        self.root.after(100, self.init_turtle)
        
        # 绑定快捷键
        self.root.bind('<Control-Return>', lambda e: self.run_code())
        self.root.bind('<Control-o>', lambda e: self.load_file())
        self.root.bind('<Control-s>', lambda e: self.save_file())
        
    def init_turtle(self):
        try:
            self.interpreter.setup_turtle(self.turtle_canvas)
            self.status_var.set("Turtle画布已初始化")
        except Exception as e:
            self.status_var.set(f"Turtle初始化失败: {e}")
    
    def run_code(self):
        code = self.code_editor.get("1.0", tk.END)
        self.status_var.set("运行中...")
        self.root.update()
        
        try:
            result = self.interpreter.run(code)
            if result is not None:
                self.append_output(f"=> {result}\n")
            self.status_var.set("运行完成")
        except Exception as e:
            self.append_output(f"错误: {e}\n")
            self.status_var.set(f"错误: {e}")
    
    def append_output(self, text):
        self.output_text.config(state=tk.NORMAL)
        self.output_text.insert(tk.END, text)
        self.output_text.see(tk.END)
        self.output_text.config(state=tk.DISABLED)
        self.root.update()
    
    def clear_output(self):
        self.output_text.config(state=tk.NORMAL)
        self.output_text.delete("1.0", tk.END)
        self.output_text.config(state=tk.DISABLED)
    
    def reset_turtle(self):
        self.interpreter.clear_turtle()
        self.status_var.set("画布已重置")
    
    def reset_env(self):
        self.interpreter = Interpreter(output_callback=self.append_output)
        self.interpreter.setup_turtle(self.turtle_canvas)
        self.clear_output()
        self.status_var.set("环境已重置")
    
    def load_file(self):
        filename = filedialog.askopenfilename(
            title="打开Cilly文件",
            filetypes=[("Cilly文件", "*.cilly"), ("所有文件", "*.*")]
        )
        if filename:
            try:
                with open(filename, 'r', encoding='utf-8') as f:
                    content = f.read()
                self.code_editor.delete("1.0", tk.END)
                self.code_editor.insert("1.0", content)
                self.status_var.set(f"已加载: {filename}")
            except Exception as e:
                messagebox.showerror("错误", f"无法打开文件: {e}")
    
    def save_file(self):
        filename = filedialog.asksaveasfilename(
            title="保存Cilly文件",
            defaultextension=".cilly",
            filetypes=[("Cilly文件", "*.cilly"), ("所有文件", "*.*")]
        )
        if filename:
            try:
                content = self.code_editor.get("1.0", tk.END)
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(content)
                self.status_var.set(f"已保存: {filename}")
            except Exception as e:
                messagebox.showerror("错误", f"无法保存文件: {e}")
    
    def load_example(self, name):
        examples = {
            'closure': '''// 闭包示例：计数器
fun mk_counter(i){
    return fun(){
        i = i + 1;
        return i;
    };
}

var c1 = mk_counter(0);
var c2 = mk_counter(0);
print("c1:", c1(), c1(), c1());
print("c2:", c2());
''',
            'recursion': '''// 递归示例：阶乘
fun fact(n){
    if(n < 1)
        return 1;
    else
        return n * fact(n-1);
}
print("5! =", fact(5));
print("10! =", fact(10));

// 斐波那契数列
fun fib(n){
    if(n <= 1)
        return n;
    else
        return fib(n-1) + fib(n-2);
}
print("fib(10) =", fib(10));
''',
            'array_object': '''// 数组和对象示例
var student = {
    name: "张三",
    age: 20,
    scores: [85, 90, 78],
    getAvg: fun(){
        return (scores[0] + scores[1] + scores[2]) / 3;
    }
};

print("姓名:", student.name);
print("年龄:", student.age);
print("成绩:", student.scores[0], student.scores[1], student.scores[2]);
print("平均分:", student.getAvg());
''',
            'square': '''// 画正方形
speed(0);
color("blue");

var i = 0;
while(i < 4){
    forward(100);
    right(90);
    i = i + 1;
}
''',
            'polygon': '''// 画多边形函数
speed(0);

fun poly(n, size, c){
    color(c);
    var i = 0;
    var angle = 360.0 / n;
    while(i < n){
        forward(size);
        right(angle);
        i = i + 1;
    }
}

// 画不同的多边形
poly(3, 80, "red");      // 三角形
penup();
goto(150, 0);
pendown();
poly(5, 50, "green");    // 五边形
penup();
goto(-150, 0);
pendown();
poly(6, 40, "blue");     // 六边形
''',
            'tree': '''// 分形树
speed(0);
penup();
goto(0, -150);
pendown();
left(90);
color("green");

var left_angle = 25;
var right_angle = 25;
var scale = 0.75;

fun tree(len){
    if (len < 5)
        return;
        
    forward(len);
    
    right(right_angle);
    tree(len * scale);
    
    left(right_angle + left_angle);
    tree(len * scale);
    
    right(left_angle);
    backward(len);
}

tree(80);
'''
        }
        
        if name in examples:
            self.code_editor.delete("1.0", tk.END)
            self.code_editor.insert("1.0", examples[name])
            self.status_var.set(f"已加载示例: {name}")

def main():
    root = tk.Tk()
    app = CillyGUI(root)
    root.mainloop()

if __name__ == '__main__':
    main()
