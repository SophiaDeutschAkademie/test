#!/usr/bin/env python3
"""index.html 안의 본문 글꼴(SodaSans 400 · 700)을 화면에 나오는 글자만 뽑아 다시 넣습니다.

  python3 tools/schrift.py [lektionen.json]

화면의 글을 고쳤거나 Lehrwerk의 과 이름이 바뀌었을 때 실행합니다. 글자가 글꼴에 없으면 그 글자만 다른 모양으로 보입니다.
  - 원본: Noto Sans CJK KR Regular · Bold(데비안 · 우분투의 fonts-noto-cjk). fonttools 가 필요합니다(pip install fonttools)
  - 과 이름은 Lehrwerk의 pdf/lektionen.json 에서 읽습니다. 파일을 주지 않으면 공개 주소에서 받습니다
  - 문항에 쓰는 SodaSerif 는 건드리지 않습니다. 문항의 글자를 바꾸면 같은 방법으로 따로 만들어야 합니다
"""
import base64
import io
import json
import os
import re
import sys
import urllib.request

from fontTools import subset
from fontTools.ttLib import TTCollection

HTML = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'index.html')
SRC = {'400': '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc', '700': '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'}
LEK = 'https://sophiadeutschakademie.github.io/SODA-Lehrwerk/pdf/lektionen.json'
FACE = r"(@font-face\{font-family:'SodaSans';src:url\(data:font/woff;base64,)([A-Za-z0-9+/=]+)(\) format\('woff'\);font-weight:(\d+))"


def items(html):
    k = b'SODA-Einstufungstest-2026'
    b = base64.b64decode(re.sub(r'\s+', '', re.search(r'<script id="items"[^>]*>(.*?)</script>', html, re.S).group(1)))
    return bytes(c ^ k[i % len(k)] for i, c in enumerate(b)).decode('utf-8')


def main():
    html = open(HTML, encoding='utf-8').read()
    lek = open(sys.argv[1], encoding='utf-8').read() if len(sys.argv) > 1 else urllib.request.urlopen(LEK).read().decode('utf-8')
    names = ''.join(x['ko'] for x in json.loads(lek)['lek'].values())
    text = re.sub(r'base64,[A-Za-z0-9+/=]+', '', html) + items(html) + names + ''.join(map(chr, range(0x20, 0x7F))) + 'ÄÖÜäöüß'
    chars = {ord(c) for c in text if ord(c) >= 0x20 and c != '\ufeff'}

    def make(m):
        face = next(f for f in TTCollection(SRC[m.group(4)]).fonts if f['name'].getDebugName(1).startswith('Noto Sans CJK KR'))
        opt = subset.Options()
        opt.flavor = 'woff'
        opt.layout_features = ['calt', 'liga', 'locl', 'kern']
        opt.name_IDs = [0, 1, 2, 3, 4, 5, 6]
        s = subset.Subsetter(opt)
        s.populate(unicodes=chars)
        s.subset(face)
        have = set(face.getBestCmap())
        lost = ''.join(sorted(chr(c) for c in chars if c not in have))
        out = io.BytesIO()
        subset.save_font(face, out, opt)
        print('SodaSans %s: 글자 %d개, %.0fKB%s' % (m.group(4), len(have), len(out.getvalue()) / 1024, ', 글꼴에 없는 글자 ' + lost if lost else ''))
        return m.group(1) + base64.b64encode(out.getvalue()).decode() + m.group(3)

    new, n = re.subn(FACE, make, html)
    if n != 2:
        sys.exit('SodaSans 글꼴 두 개를 찾지 못했습니다')
    open(HTML, 'w', encoding='utf-8', newline='\n').write(new)


if __name__ == '__main__':
    main()
