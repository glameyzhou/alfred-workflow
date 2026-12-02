#!/usr/bin/env python3
"""Alfred 有道词典/翻译（官方 文本翻译 API v3）。

鉴权：config.json 放 appKey/appSecret（申请地址 https://ai.youdao.com → 自然语言翻译）。
config.json 已 gitignore，密钥不入库。
"""
import hashlib
import json
import os
import sys
import time
import urllib.request
import urllib.parse

BASE = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.path.join(BASE, 'config.json')
API = 'https://openapi.youdao.com/api'

LANGS = {
    'auto': 'auto', 'zh': 'zh-CHS', 'en': 'en', 'ja': 'ja', 'ko': 'ko',
    'fr': 'fr', 'ru': 'ru', 'pt': 'pt', 'es': 'es', 'de': 'de', 'it': 'it', 'vi': 'vi',
}


def load_config():
    if not os.path.exists(CONFIG):
        return None
    try:
        return json.load(open(CONFIG))
    except Exception:
        return None


def truncate(q: str) -> str:
    n = len(q)
    return q if n <= 20 else q[:10] + str(n) + q[-10:]


def translate(q: str, frm: str, to: str):
    cfg = load_config()
    if not cfg or not cfg.get('appKey') or not cfg.get('appSecret'):
        return None, None
    salt = str(int(time.time() * 1000))
    curtime = str(int(time.time()))
    sign_input = cfg['appKey'] + truncate(q) + salt + curtime + cfg['appSecret']
    sign = hashlib.sha256(sign_input.encode('utf-8')).hexdigest()
    data = urllib.parse.urlencode({
        'q': q, 'from': frm, 'to': to,
        'appKey': cfg['appKey'], 'salt': salt,
        'sign': sign, 'signType': 'v3', 'curtime': curtime,
    }).encode('utf-8')
    req = urllib.request.Request(API, data=data,
                                 headers={'Content-Type': 'application/x-www-form-urlencoded'})
    with urllib.request.urlopen(req, timeout=6) as resp:
        return json.loads(resp.read().decode('utf-8')), cfg


def main():
    raw = ' '.join(sys.argv[1:]).strip().strip('"').strip("'")
    items = []
    cfg = load_config()
    if not cfg or not cfg.get('appKey') or not cfg.get('appSecret'):
        items.append({
            'title': '有道词典未配置',
            'subtitle': '申请地址 https://ai.youdao.com → 自然语言翻译，然后在 config.json 填入 appKey/appSecret',
            'valid': False,
            'text': {'copy': 'https://ai.youdao.com', 'largetype': 'https://ai.youdao.com'},
        })
        print(json.dumps({'items': items}, ensure_ascii=False))
        return

    # 解析语言语法 yd [src=>dst] 待查词
    frm, to = 'auto', 'zh-CHS'
    q = raw
    head = raw.split(' ', 1)[0]
    if '=>' in head and len(raw.split(' ', 1)) > 1:
        try:
            a, b = head.split('=>')
            frm, to = LANGS.get(a.strip().lower(), a.strip()), LANGS.get(b.strip().lower(), b.strip())
            q = raw.split(' ', 1)[1]
        except Exception:
            pass

    if not q.strip():
        items.append({'title': '输入待查词/句', 'subtitle': 'yd hello / yd en=>zh hello（默认 自动→中文）', 'valid': False})
        print(json.dumps({'items': items}, ensure_ascii=False))
        return

    try:
        data, _ = translate(q, frm, to)
    except Exception as e:
        items.append({'title': '查询失败', 'subtitle': str(e)[:120], 'valid': False})
        print(json.dumps({'items': items}, ensure_ascii=False))
        return

    if not data or data.get('errorCode') not in ('0', 0):
        code = (data or {}).get('errorCode', '?')
        items.append({'title': f'有道返回错误码 {code}', 'subtitle': '检查 appKey/appSecret 与账户额度', 'valid': False})
        print(json.dumps({'items': items}, ensure_ascii=False))
        return

    translation = ' '.join(data.get('translation', []))
    basic = data.get('basic') or {}
    phonetic = basic.get('phonetic', '')
    explains = basic.get('explains', [])
    web = data.get('web', [])
    # 词典入口：短语/词条
    dict_url = 'https://dict.youdao.com/search?q=' + urllib.parse.quote(q)

    # 主结果行：翻译（回车复制）
    items.append({
        'uid': 'yd-trans', 'arg': translation, 'title': translation,
        'subtitle': f'{q}　{frm} → {to}',
        'text': {'copy': translation, 'largetype': translation},
        'valid': True,
        'mods': {
            'shift': {'arg': dict_url, 'subtitle': '⇧ 在有道词典网页打开', 'valid': True},
        },
    })
    # 音标 + 释义行
    if phonetic:
        items.append({'uid': 'yd-ph', 'arg': phonetic, 'title': f'🔊 {phonetic}', 'subtitle': '音标　回车复制', 'valid': True})
    for i, e in enumerate(explains[:6]):
        items.append({'uid': f'yd-ex-{i}', 'arg': e, 'title': e, 'subtitle': '释义', 'valid': True})
    # 网络释义
    for w in web[:3]:
        for v in (w.get('value') or [])[:1]:
            items.append({'uid': f'yd-web-{w.get("key")}', 'arg': v, 'title': v, 'subtitle': f'网络释义 · {w.get("key")}', 'valid': True})

    print(json.dumps({'items': items}, ensure_ascii=False))


if __name__ == '__main__':
    main()
