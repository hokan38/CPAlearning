import pymupdf, re, json, collections
RK = re.compile(r'^(A|B|C|Ａ|Ｂ|Ｃ|知識整理)([～〜~](A|B|C|Ａ|Ｂ|Ｃ))?$')
norm = lambda s: s.translate(str.maketrans('ＡＢＣ〜~','ABC～～'))
out = []
for f in ['kt1.pdf','kt2.pdf','kt3.pdf']:
    d = pymupdf.open(f)
    for pi, p in enumerate(d):
        words = p.get_text("words")
        refs = [w for w in words if re.fullmatch(r'p\d+-\d+', w[4])]
        if len(refs) < 3: continue
        xr = max(w[2] for w in refs)
        ranks = [w for w in words if w[0] > xr and RK.match(w[4])]
        # merge "A" "～" "B" split tokens on same line
        rk2 = []
        for w in sorted([w for w in words if w[0] > xr], key=lambda w:(round(w[1]),w[0])):
            if rk2 and abs(rk2[-1][1]-w[1])<2 and (w[4] in '～〜~' or rk2[-1][4].endswith(('～','〜','~'))):
                a=rk2[-1]; rk2[-1]=(a[0],a[1],w[2],a[3],a[4]+w[4]); continue
            rk2.append(w)
        ranks = [w for w in rk2 if RK.match(norm(w[4]))]
        # horizontal rules
        ys = sorted({round(it['rect'].y0,1) for dr in p.get_drawings() for it in [dr] if dr['rect'].height < 1.5 and dr['rect'].width > 150})
        def block(y):
            lo = max([v for v in ys if v <= y], default=-1); hi = min([v for v in ys if v > y], default=1e9); return (lo, hi)
        for r in refs:
            yc = (r[1]+r[3])/2
            line = " ".join(w[4] for w in words if abs((w[1]+w[3])/2 - yc) < 3 and w[2] < r[0])
            same = [w for w in ranks if abs((w[1]+w[3])/2 - yc) < 3]
            if same: rk = same[0]; how='line'
            else:
                b = block(yc); inb = [w for w in ranks if b[0] <= (w[1]+w[3])/2 < b[1]]
                if len(inb)==1: rk=inb[0]; how='block'
                elif ranks: rk=min(ranks,key=lambda w: abs((w[1]+w[3])/2-yc)); how='near'
                else: continue
            ch, pg = map(int, r[4][1:].split('-'))
            out.append({"ch": ch, "pg": pg, "head": line, "rank": norm(rk[4]), "how": how})
json.dump(out, open('tb_ranks.json','w'), ensure_ascii=False, indent=0)
print(len(out), collections.Counter(o['how'] for o in out), collections.Counter(o['rank'] for o in out))
for o in out:
    if o['ch'] in (7,3): print(o['ch'],o['pg'], o['rank'], o['how'], o['head'][:40])
