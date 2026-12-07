"""枠形式（frag_v3）に書き直した章フラグメントの検査。
使い方: python3 check_v3.py frag_v3/chNN.html   （元の frag/chNN.html と問の数・問題文・入れる語を照合する）"""
import os
import re
import sys

def strip(h):
    return re.sub(r"\s+", "", re.sub(r"<[^>]+>", "", h))


def norm(t):
    t = re.sub(r"<[^>]+>", "", t)
    t = t.replace("国際財務報告基準", "IFRS").replace("ＩＦＲＳ", "IFRS")
    for a, b in (("または", "又は"), ("および", "及び"), ("ならびに", "並びに"), ("％", "%")):
        t = t.replace(a, b)
    return re.sub(r"[\s、。「」『』・,，（）()：:]", "", t)


def bigrams(t):
    return {t[i:i + 2] for i in range(len(t) - 1)}


def missing_terms(pt_html, body_html):
    pt = re.sub(r"<[^>]+>", "", pt_html).replace("入れる語", "", 1)
    pt = pt.split("。")[0]
    body = norm(body_html)
    bb = bigrams(body)
    miss = []
    for seg in re.split(r"[／/]", pt):
        for ch in re.split(r"[＝=→⇒＋+・（）()]", seg):
            c = norm(ch)
            if len(c) < 2:
                continue
            if c in body:
                continue
            g = bigrams(c)
            if g and len(g & bb) / len(g) >= 0.75:
                continue
            miss.append(ch.strip())
    return miss



p = sys.argv[1]
s = open(p).read()
orig_p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "frag", os.path.basename(p))
o = open(orig_p).read()
err, warn = [], []

if not re.search(r'<section class="chap" id="ch\d\d">', s):
    err.append("section開始なし")
if not s.rstrip().endswith("</section>"):
    err.append("</section>で終わっていない")
for tag in ("div", "p", "section", "b", "k", "span"):
    oo = len(re.findall(rf"<{tag}[\s>]", s))
    c = len(re.findall(rf"</{tag}>", s))
    if oo != c:
        err.append(f"<{tag}> 開閉不一致 {oo}/{c}")

ITEM = r'<div class="item">(.*?)(?=<div class="item">|<div class="pb">|<h2|</section>)'


def items(h):
    out = {}
    for m in re.finditer(ITEM, h, re.S):
        b = m.group(1)
        th = re.search(r'<div class="th">([ABC]-\d+)', b)
        if th:
            out[th.group(1)] = b
    return out


new, old = items(s), items(o)
if list(new) != list(old):
    err.append(f"問の並び・数が元と違う: 元{list(old)} / 新{list(new)}")

LIM = {"A": (330, 480), "B": (280, 430)}
lens = []
for lab, b in new.items():
    ob = old.get(lab, "")
    for cls in ("th", "q", "pt"):
        x = re.search(rf'<div class="{cls}">(.*?)</div>', b, re.S)
        y = re.search(rf'<div class="{cls}">(.*?)</div>', ob, re.S)
        if (x.group(1) if x else None) != (y.group(1) if y else None):
            err.append(f"{lab} .{cls} が元と違う（変えてはいけない）")
    if lab.startswith("C"):
        if b != ob:
            warn.append(f"{lab} Cランクは元のまま残す")
        continue
    if 'class="nt"' in b:
        err.append(f"{lab} .nt（補足）が残っている → 解説に統合する")
    boxes = re.findall(r'<div class="std( jp| ifrs)?"><span class="tag">([^<]+)</span><b>([^<]+)</b>\s*(.*?)</div>', b, re.S)
    if not boxes:
        err.append(f"{lab} 枠(.std)がない、または形が違う")
        continue
    for cls, tag, yo, body in boxes:
        if len(tag) > 5:
            warn.append(f"{lab} タグが長い: {tag}")
        if len(yo) > 40:
            warn.append(f"{lab} 要旨が長い({len(yo)}字): {yo}")
        if "<p>" not in body:
            err.append(f"{lab} 枠[{tag}]に<p>がない")
        if re.search(r"<ol|<ul|<li", body):
            err.append(f"{lab} 枠[{tag}]に箇条書きタグ")
    btxt = "".join(x[3] for x in boxes)
    n = len(strip(btxt))
    lens.append(n)
    qh = re.search(r'<div class="q">(.*?)</div>', b, re.S).group(1)
    multi = bool(re.search(r"\(\d\)|（\d）|\([a-e]\)|（[a-eａ-ｅ]）|[①②③]|二つ|三つ|四つ|五つ|[2-9２-９]つ|[2-5２-５二三四五]点|それぞれ|場合|対比|違い|比較", strip(qh)))
    lim = LIM[lab[0]][1 if multi else 0]
    if n > lim:
        warn.append(f"{lab} 答案文{n}字（目安{lim}）")
    ptm = re.search(r'<div class="pt">(.*?)</div>', b, re.S)
    if ptm:
        mt = missing_terms(ptm.group(1), btxt)
        if mt:
            why = re.search(r'<p class="why">(.*?)</p>', b, re.S)
            mt2 = missing_terms(ptm.group(1), btxt + (why.group(1) if why else ""))
            warn.append(f"{lab} 入れる語が枠内にない？: {'／'.join(mt)}" + ("（解説にもない）" if mt2 else "（解説にはある）"))

avg = int(sum(lens) / len(lens)) if lens else 0
print(f"{p}: AB={len(lens)} errors={len(err)} warns={len(warn)} 平均答案文{avg}字")
for w in warn:
    print("   ", w)
for e in err:
    print(" -", e)
sys.exit(1 if err else 0)
