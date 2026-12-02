#!/usr/bin/env python3
"""Alfred 进制转换 Script Filter。

识别规则：
- 0x/0X → 十六进制；0b/0B → 二进制；0o/0O → 八进制（显式前缀，最可靠）
- 含 a-f 的裸串 → 十六进制
- 纯数字：只含 0/1 且长度 ≥2（如 01001）→ 同时给出「按十进制」与「按二进制」两种解释，↑↓ 自选
- 其余纯数字 → 十进制
"""
import json
import re
import sys


def interpret(q: str):
    """返回 [(数值, 来源说明), ...]：纯 0/1 串给两种解释，其余单一解释。"""
    ql = q.lower()
    out = []
    if not q:
        return out
    try:
        if ql.startswith('0x'):
            out.append((int(q, 16), '十六进制输入（0x 前缀）'))
        elif ql.startswith('0b'):
            out.append((int(q, 2), '二进制输入（0b 前缀）'))
        elif ql.startswith('0o'):
            out.append((int(q, 8), '八进制输入（0o 前缀）'))
        elif re.fullmatch(r'[0-9]+', q):
            if len(q) >= 2 and re.fullmatch(r'[01]+', q):
                out.append((int(q, 10), '按十进制解释（纯 0/1 串，另有二进制解释在下方）'))
                out.append((int(q, 2), '按二进制解释（纯 0/1 串；可用 0b 前缀强制）'))
            else:
                out.append((int(q, 10), '十进制输入（纯数字）'))
        elif re.fullmatch(r'[0-9a-f]+', ql):
            out.append((int(q, 16), '十六进制输入（裸串按 hex 识别）'))
    except ValueError:
        pass
    return out


def rows_of(n: int):
    return [
        ('DEC 十进制', f'{n:,}'.replace(',', '_')),
        ('HEX 十六进制', hex(n)),
        ('BIN 二进制', bin(n)[2:]),
        ('OCT 八进制', oct(n)[2:]),
    ]


def main() -> None:
    raw = ' '.join(sys.argv[1:]).strip().strip('"').strip("'")
    q = raw.replace(' ', '').replace('_', '')
    with open('debug.log', 'a') as lf:  # 排障用：记录每次收到的 argv
        lf.write(repr(sys.argv) + '\n')

    items = []
    for n, src in interpret(q):
        for i, (label, val) in enumerate(rows_of(n)):
            items.append({
                'uid': f'conv-{n}-{i}',
                'arg': val,
                'title': val,
                'subtitle': f'{src} → {label}　回车复制',
                'text': {'copy': val, 'largetype': val},
                'valid': True,
            })
    if not items:
        items.append({
            'title': f'无法识别：{q}' if q else '输入数值：255 / 0xff / 0b1010 / 01001（纯 0/1 双解释）',
            'subtitle': '支持：0x1F / 0b1010 / 0o17 / 255 / ff / 01001',
            'valid': False,
        })
    print(json.dumps({'items': items}, ensure_ascii=False))


if __name__ == '__main__':
    main()
