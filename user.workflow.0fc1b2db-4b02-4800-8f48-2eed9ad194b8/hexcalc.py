#!/usr/bin/env python3
"""Alfred 十六进制计算器：+ - * / 与括号；裸数字按 16 进制，0x/0b/0o 前缀强制。"""
import ast
import json
import re
import sys

OPS = {
    ast.Add: lambda a, b: a + b,
    ast.Sub: lambda a, b: a - b,
    ast.Mult: lambda a, b: a * b,
    ast.Div: lambda a, b: a / b,
    ast.FloorDiv: lambda a, b: a // b,
    ast.Mod: lambda a, b: a % b,
    ast.USub: lambda a: -a,
    ast.UAdd: lambda a: a,
}


def parse_token(t: str) -> int:
    tl = t.lower()
    if tl.startswith('0x'):
        return int(t, 16)
    if tl.startswith('0b'):
        return int(t, 2)
    if tl.startswith('0o'):
        return int(t, 8)
    return int(t, 16)  # 裸数字 = 十六进制（本计算器的语义）


def to_python_expr(q: str) -> str:
    return re.sub(
        r'0x[0-9a-fA-F]+|0b[01]+|0o[0-7]+|[0-9a-fA-F]+',
        lambda m: str(parse_token(m.group(0))),
        q,
    )


def evaluate(node):
    if isinstance(node, ast.Expression):
        return evaluate(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, int):
        return node.value
    if isinstance(node, ast.Constant) and isinstance(node.value, float):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in OPS:
        return OPS[type(node.op)](evaluate(node.left), evaluate(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in OPS:
        return OPS[type(node.op)](evaluate(node.operand))
    raise ValueError('不支持的表达式节点')


def main() -> None:
    raw = ' '.join(sys.argv[1:]).strip().strip('"').strip("'")
    q = raw.replace(' ', '').replace('_', '')
    with open('debug.log', 'a') as lf:
        lf.write(repr(sys.argv) + '\n')

    items = []
    try:
        if not q:
            raise ValueError('empty')
        if not re.fullmatch(r'[0-9a-fA-FxXoObB+\-*/().]+', q):
            raise ValueError('charset')
        if not re.search(r'[0-9a-fA-F]', q):
            raise ValueError('charset')
        result = evaluate(ast.parse(to_python_expr(q), mode='eval'))
        if isinstance(result, float):
            if result == int(result):
                result = int(result)
            else:
                items.append({
                    'uid': 'hexcalc-float', 'arg': str(result), 'title': str(result),
                    'subtitle': '结果为非整数，仅十进制　回车复制', 'valid': True,
                    'text': {'copy': str(result), 'largetype': str(result)},
                })
        if isinstance(result, int) and not items:
            rows = [
                ('HEX 十六进制', hex(result)),
                ('DEC 十进制', str(result)),
                ('BIN 二进制', bin(result)[2:] if result >= 0 else '- ' + bin(-result)[2:]),
                ('OCT 八进制', oct(result)[2:] if result >= 0 else '- ' + oct(-result)[2:]),
            ]
            if result < 0:  # 地址运算常见：补码视角（32 位无符号）
                rows.append(('补码视角 uint32', hex(result % (1 << 32))))
            for i, (label, val) in enumerate(rows):
                items.append({
                    'uid': f'hexcalc-{i}', 'arg': val, 'title': val,
                    'subtitle': f'{q} = 　{label}　回车复制', 'valid': True,
                    'text': {'copy': val, 'largetype': val},
                })
    except Exception:
        items.append({
            'title': f'无法计算：{raw}' if q else '输入表达式：0x345-0x10 / 345-10 / ff+1',
            'subtitle': '支持 + - * / ( )；裸数字按十六进制；0x/0b/0o 前缀强制',
            'valid': False,
        })
    print(json.dumps({'items': items}, ensure_ascii=False))


if __name__ == '__main__':
    main()
