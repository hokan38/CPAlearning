"""章別フラグメント(frag/chNN.html)を1冊のPDFに綴じる。
使い方: python3 build_all.py  → 会計実務_論述ドリル_全章.pdf
"""
import glob, json, os, re, subprocess, sys
import pymupdf

HERE = os.path.dirname(os.path.abspath(__file__))
FRAG = os.environ.get("DRILL_FRAG") or os.path.join(HERE, "frag_v3")  # 第3版（枠形式）。旧版は frag/
def _find_chrome():
    import glob
    for pat in ("/opt/pw-browsers/chromium_headless_shell-*/chrome-*/chrome-headless-shell",
                "/opt/pw-browsers/chromium_headless_shell-*/chrome-linux/headless_shell"):
        hits = sorted(glob.glob(pat))
        if hits: return hits[-1]
    return "/opt/pw-browsers/chromium/chrome"
CHROME = _find_chrome()
OUT_HTML = os.environ.get("DRILL_HTML") or os.path.join(HERE, "all_drill.html")
OUT_PDF = os.environ.get("DRILL_OUT") or os.path.join(HERE, "会計実務_論述ドリル_全章.pdf")

CSS = """
@page { size: 14.333in 10.125in; margin: 0.45in 0.5in 0.55in; }
* { box-sizing: border-box; }
html, body { margin:0; padding:0; }
body { font-family:"Noto Sans CJK JP","Noto Sans JP",sans-serif; font-size:9.3pt; line-height:1.65; color:#222; background:#fff; }
h1.cover { font-size:22pt; color:#c1121f; margin:120pt 0 8pt; }
.cover-wrap { max-width:6.2in; }
.cover-sub { font-size:11pt; color:#444; margin-bottom:30pt; }
h1.chap { font-size:15pt; margin:0 0 10pt; color:#c1121f; break-before:page; }
h1.chap small { display:block; font-size:8.5pt; color:#444; font-weight:normal; margin-top:2pt; }
.pb { height:14pt; }
h2 { font-size:12pt; margin:0 0 10pt; color:#fff; background:#c1121f; padding:4pt 8pt; border-radius:3pt; }
h2 span { font-weight:normal; font-size:8.5pt; margin-left:8pt; }
h2.b { background:#8a1c26; } h2.c { background:#666; }
h2.toc { break-before:page; }
.lead { font-size:8.8pt; padding:6pt 9pt; border-left:3px solid #c1121f; background:#fdf1f2; margin:0 0 12pt; line-height:1.6; }
.item { margin:0 0 16pt; break-inside:avoid; }
.rk { display:inline-block; font-size:7.5pt; font-weight:bold; color:#fff; padding:0 5pt; border-radius:2pt; margin-right:6pt; vertical-align:1pt; }
.rkA { background:#c1121f; } .rkAB { background:#a3172a; } .rkB { background:#8a1c26; } .rkBC { background:#7a5a5e; } .rkC { background:#8c8c8c; } .rkK { background:#fff; color:#666; border:0.6pt solid #999; }
.ron { font-size:7.8pt; color:#8a1c26; margin:0 0 3pt; line-height:1.4; }
.ron b { font-weight:bold; margin-right:4pt; } .ron span { color:#999; margin-left:6pt; }
.row { display:grid; grid-template-columns: 1fr 1fr; column-gap:0; margin:0 0 14pt; break-inside:avoid; }
.row .left { padding-right:22pt; border-right:0.8pt dashed #c1121f; }
.row .right { padding-left:22pt; }
.spreadhead { display:grid; grid-template-columns:1fr 1fr; font-size:8pt; color:#999; margin:0 0 6pt; }
.spreadhead div:last-child { text-align:right; }
h2 { break-after:avoid; }
.item .th { font-weight:bold; color:#c1121f; font-size:11pt; border-bottom:1.2pt solid #c1121f; padding-bottom:2pt; margin-bottom:6pt; }
.th span { font-weight:normal; color:#666; font-size:8.5pt; margin-left:8pt; }
.q { background:#f4f4f4; border-radius:3pt; padding:6pt 9pt; margin:0 0 6pt; }
.q b { color:#c1121f; margin-right:6pt; }
.a { padding:2pt 4pt 0; }
.a .l { display:inline-block; font-weight:bold; color:#fff; background:#c1121f; font-size:8pt; padding:0 6pt; border-radius:2pt; margin-bottom:3pt; }
.a p { margin:0 0 4pt; }
.a ol, .a ul { margin:0 0 4pt; padding-left:18pt; }
.a li { margin:0 0 2pt; }
.std { border-left:3pt solid #555; border-radius:2pt; padding:4pt 8pt 3pt 9pt; margin:3pt 0 6pt; background:#f5f5f5; }
.std.ifrs { border-color:#1d4e89; background:#f1f5fa; }
.std.jp { border-color:#c1121f; background:#fdf3f4; }
.std .tag { display:inline-block; font-size:7.6pt; font-weight:bold; color:#fff; background:#555; padding:0 6pt; border-radius:2pt; margin-right:6pt; vertical-align:1pt; }
.std.ifrs .tag { background:#1d4e89; } .std.jp .tag { background:#c1121f; }
.std > b { font-size:9.6pt; }
.std p { margin:3pt 0 2pt; }
.why { margin:2pt 0 4pt; font-size:8.8pt; color:#333; }
.why b { display:block; color:#555; }
k { color:#c1121f; font-weight:bold; font-style:normal; }
.nt { margin:3pt 0 0; padding:3pt 8pt; background:#f4f6f8; border-radius:2pt; font-size:8.2pt; color:#555; }
.nt b { color:#334155; margin-right:5pt; }
.pt { margin:4pt 0 0; padding:4pt 9pt; border-top:0.6pt dotted #c1121f; font-size:8.3pt; color:#555; }
.pt b { color:#c1121f; margin-right:4pt; }
table.toc { border-collapse:collapse; width:100%; font-size:9.5pt; }
table.toc td { padding:3pt 4pt; border-bottom:0.5pt dotted #bbb; vertical-align:top; }
table.toc td.n { text-align:right; width:36pt; white-space:nowrap; }
table.toc td.c { width:130pt; color:#555; font-size:8.5pt; white-space:nowrap; }
.tocwrap { column-count:2; column-gap:26pt; column-rule:0.5pt solid #ddd; font-size:8.3pt; line-height:1.35; }
a.tr, div.tr { display:flex; align-items:baseline; gap:5pt; padding:1.6pt 2pt; border-bottom:0.4pt dotted #ccc; break-inside:avoid; color:#222; text-decoration:none; }
a.tr .t { flex:1; } a.tr .y { color:#555; font-size:7.6pt; white-space:nowrap; } a.tr .y b { color:#c1121f; margin-left:4pt; } a.tr .y i { color:#bbb; font-style:normal; }
a.tr .n { width:22pt; text-align:right; white-space:nowrap; color:#333; }
a.tr .rk { margin-right:0; font-size:6.8pt; padding:0 3pt; }
a.tr.ch { font-weight:bold; font-size:9.3pt; color:#c1121f; border-bottom:1pt solid #c1121f; margin-top:7pt; break-after:avoid; }
a.tr.ch .y { color:#c1121f; font-size:7.8pt; font-weight:normal; }
div.tr.sec { color:#8a1c26; font-size:7.6pt; border:none; padding:3pt 2pt 0; break-after:avoid; }
.foot { font-size:7pt; color:#777; margin-top:8pt; }
"""

def load_frags():
    frags = []
    for f in sorted(glob.glob(os.path.join(FRAG, "ch*.html"))):
        s = open(f).read()
        m = re.search(r'<h1 class="chap">(第(\d+)章[^<]*)<small>([^<]*)</small>', s)
        if not m:
            print("skip (no h1):", f); continue
        frags.append({"file": f, "num": int(m.group(2)), "title": m.group(1).strip(), "sub": m.group(3), "html": s})
    frags.sort(key=lambda x: x["num"])
    return frags

def counts(sub):
    m = re.search(r'A\s*(\d+)問／B\s*(\d+)問／C\s*(\d+)問', sub)
    return m.groups() if m else ("-", "-", "-")

ITEM_RE = re.compile(r'<div class="item">\s*(<div class="th">.*?</div>)\s*(<div class="q">.*?</div>)\s*(<div class="a">.*?)(<div class="pt">.*?</div>)?\s*</div>(?=\s*(?:<div class="item">|<div class="pb">|<h2|</section>))', re.S)

TBR = json.load(open(os.path.join(HERE, "tb_rank.json")))  # 教科書の章目次の重要度（map_tb_rank.py で作成）
RK_CLS = {"A": "A", "A～B": "AB", "B": "B", "B～C": "BC", "C": "C", "知識整理": "K"}
ORDER_FILE = os.path.join(HERE, "frag", "order.json")
ORDER = json.load(open(ORDER_FILE)) if os.path.exists(ORDER_FILE) else {}


YEAR_RE = re.compile(r"平\d+|令元|令\d+")

def years_of(text):
    """「平26・令3」等から出題年度のリスト（重複なし・出現順）を返す。"""
    out = []
    for y in YEAR_RE.findall(text or ""):
        if y not in out:
            out.append(y)
    return out

def chap_years(sub):
    """章見出しの「出題実績：…」から出題年度を返す（「なし」「直接の出題なし」は0回）。"""
    m = re.search(r"出題実績：([^｜]*)", sub)
    t = m.group(1) if m else ""
    if re.match(r"\s*(直接の出題)?なし", t):
        return []
    return years_of(re.split(r"[（(。]", t)[0])

def chap_key(fr):
    m = re.search(r'<section class="chap" id="(ch\d+)">', fr["html"])
    return m.group(1) if m else f'ch{fr["num"]:02d}'

def chap_items(fr):
    """章内の全問（重要度A・B・C）を、本文と同じ並び（教科書の論点順）で返す。番号は「章-通し番号」。"""
    key = chap_key(fr)
    info = {}
    for mm in ITEM_RE.finditer(fr["html"]):
        th = mm.group(1)
        m = re.match(r'<div class="th">([ABC]-\d+)　([^<]*)(?:<span>([^<]*)</span>)?', th)
        if not m:
            continue
        lab, title, yr = m.group(1), m.group(2).strip(), m.group(3) or ""
        r = next((r for r in ORDER.get(key, []) if r["label"] == lab), {})
        rank = TBR.get(key, {}).get(lab, {}).get("rank", "?")
        info[lab] = {"label": lab, "title": title, "yr": yr, "years": years_of(yr), "rank": rank,
                     "rcls": RK_CLS.get(rank, "C"),
                     "sec": (r.get("ronten") or "").split("›")[0].strip(), "anchor": f"q-{key}-{lab}"}
    order = [r["label"] for r in ORDER.get(key, []) if r["label"] in info]
    order += [l for l in info if l not in order]
    out = [info[l] for l in order]
    for i, it in enumerate(out, 1):
        it["no"] = f'{fr["num"]}-{i}'
    return out

def rank_counts(items):
    c = {}
    for it in items:
        c[it["rank"]] = c.get(it["rank"], 0) + 1
    return "・".join(f"{k} {c[k]}問" for k in ("A", "A～B", "B", "B～C", "C", "知識整理") if k in c)

def to_spread(fr):
    """章内の全問を教科書の論点順（order.json）に並べ、各問を「左＝問題／右＝解答例」の1行(.row)に変換する。
    各問の見出しに教科書の重要度バッジと「章-通し番号」を付ける。"""
    html = fr["html"]
    key = chap_key(fr)
    head = html[:html.index("<h2")] if "<h2" in html else html
    items = chap_items(fr)
    head = re.sub(r'重要度A\s*\d+問／B\s*\d+問／C\s*\d+問', f'全{len(items)}問（教科書の重要度 {rank_counts(items)}）', head)
    meta = {it["label"]: it for it in items}
    blocks = {}
    for mm in ITEM_RE.finditer(html):
        lab = re.match(r'<div class="th">([ABC]-\d+)', mm.group(1)).group(1)
        it = meta[lab]
        th, q, a, pt = mm.group(1), mm.group(2), mm.group(3), mm.group(4) or ""
        if not a.rstrip().endswith("</div>"):
            a = a + "</div>"
        badge = "知識整理" if it["rank"] == "知識整理" else f'重要度{it["rank"]}'
        th = th.replace(f'<div class="th">{lab}', f'<div class="th"><span class="rk rk{it["rcls"]}">{badge}</span>{it["no"]}', 1)
        info = next((r for r in ORDER.get(key, []) if r["label"] == lab), None)
        ron = (f'<div class="ron"><b>論点</b>{info["ronten"]}<span>教科書 {info["tbpage"]}</span></div>'
               if info and info.get("ronten") else "")
        blocks[lab] = (f'<div class="row" id="{it["anchor"]}"><div class="left">{ron}{th}{q}</div>'
                       f'<div class="right">{a}{pt}</div></div>')
    return head + "".join(blocks[it["label"]] for it in items) + "</section>\n"

def build_html(frags, pages=None):
    """pages: アンカー名 → ページ番号（1始まり）。目次のページ番号に使う。"""
    pages = pages or {}
    rows = []
    for fr in frags:
        key = chap_key(fr)
        items = chap_items(fr)
        cy = chap_years(fr["sub"])
        cnt = f"出題{len(cy)}回" if cy else "出題なし"
        rows.append(f'<a class="tr ch" href="#{key}"><span class="t">{fr["title"]}</span>'
                    f'<span class="y">{cnt}｜{len(items)}問</span><span class="n">{pages.get(key, "")}</span></a>')
        last = None
        for it in items:
            if it["sec"] and it["sec"] != last:
                rows.append(f'<div class="tr sec">{it["sec"]}</div>')
                last = it["sec"]
            n = len(it["years"])
            yr = f'{it["yr"]}<b>{n}回</b>' if n else '<i>—</i>'
            rows.append(f'<a class="tr" href="#{it["anchor"]}"><span class="rk rk{it["rcls"]}">{"知識" if it["rank"] == "知識整理" else it["rank"]}</span>'
                        f'<span class="t">{it["no"]}　{it["title"]}</span><span class="y">{yr}</span>'
                        f'<span class="n">{pages.get(it["anchor"], "")}</span></a>')
    toc_html = '<div class="tocwrap">' + "".join(rows) + '</div>'
    total = sum(len(chap_items(fr)) for fr in frags)
    html = f"""<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8"><title>会計実務 論述ドリル 全章</title><style>{CSS}</style></head><body>
<h1 class="cover">会計実務 論述ドリル</h1>
<div class="cover-sub">修了考査対策編 全章｜問題文＋解答例（要旨・答案文・解説）｜全{total}問</div>
<div class="cover-wrap"><div class="lead"><b>使い方</b><br>
⓪見開き構成。左ページが問題、右ページが解答例。右を隠して左だけ読み、書いてから右を開く。<br>
①問題文を読み、解答例を隠して6分で答案を書く。重要度A・A～Bは全文、Bは骨子、C・知識整理は要旨が言えればよい。<br>
②解答例は論点ごとの枠に分かれている。枠の見出し（太字）が要旨、枠の中の文章が答案にそのまま書ける文章。枠を上から順につなげると1つの答案になる。枠の下の「解説」は答案に書かなくてよい補足・背景。<br>
②′末尾の「入れる語」が自分の答案に入っていれば合格。<br>
③章内の問は教科書の論点順（記載順）に並べ、各問の上に該当する教科書の見出しとページを付けている。各問の左上のバッジが教科書の重要度、その右が問番号（章-通し番号）。2周目からはA・A～Bだけ書き、Bは読んで再現できるかを確認する。<br>
④章の順番は教科書どおり。先にやるなら出題頻度の高い章（企業結合・金融商品・収益認識・連結・税効果・退職給付）から。</div>
<div class="lead" style="background:#f4f4f4;border-color:#888"><b>重要度の意味（教科書の各章の目次に記載の重要度）</b><br>
A＝過去の出題実績や他の論点との関連性から、最優先に押さえなければならない論点。<br>
B＝合格のために押さえる必要がある論点。ここまでは守備範囲に入れておく。<br>
C＝出題実績・関連性・難易度などから、優先的に押さえる必要はない論点。<br>
知識整理＝有しておくべき知識として、ひと通り確認しておきたい部分。<br>
A～B・B～Cは教科書の表示どおり。各問は、その問が扱う教科書の見出しの重要度を表示している。</div></div>
<h2 class="toc">目次<span>各問の右に過去の出題年度と回数（平26〜令7の修了考査）、右端がページ。タップでその問へ飛ぶ。</span></h2>
{toc_html}
{''.join(to_spread(fr) for fr in frags)}
<p class="foot">出典：CPA会計学院 修了考査対策講座2026 会計実務テキスト（講義反映版）、講義音声、修了考査過去問解答例。</p>
</body></html>"""
    return html

def render(html):
    open(OUT_HTML, "w").write(html)
    subprocess.run([CHROME, "--headless", "--disable-gpu", "--no-sandbox",
                    f"--print-to-pdf={OUT_PDF}", "--no-pdf-header-footer", OUT_HTML],
                   check=True, capture_output=True)
    return pymupdf.open(OUT_PDF)

def anchor_pages(doc):
    """Chromeが書き出す名前付きリンク先（id）→ ページ番号（1始まり）。"""
    out = {}
    for name, d in doc.resolve_names().items():
        if isinstance(d, dict) and d.get("page", -1) >= 0:
            out[name] = d["page"] + 1
    return out

def build_outline(doc, frags, pages):
    """GoodNotes等で見えるPDFアウトライン: 目次 / 章（出題回数） > 節 > 各問（出題回数）。"""
    toc = [[1, "目次", 2]]
    for fr in frags:
        key = chap_key(fr)
        if key not in pages:
            continue
        cy = chap_years(fr["sub"])
        toc.append([1, fr["title"].replace("　", " ") + (f"（出題{len(cy)}回）" if cy else ""), pages[key]])
        last = None
        for it in chap_items(fr):
            pg = pages.get(it["anchor"])
            if not pg:
                continue
            if it["sec"] and it["sec"] != last:
                toc.append([2, it["sec"], pg]); last = it["sec"]
            n = len(it["years"])
            toc.append([3 if it["sec"] else 2, f'{it["no"]} {it["title"]}〔{it["rank"]}〕' + (f"（出題{n}回）" if n else ""), pg])
    doc.set_toc(toc)
    return toc

def stamp_page_numbers(doc):
    for i in range(1, doc.page_count):
        p = doc[i]
        p.insert_text((p.rect.width / 2 - 8, p.rect.height - 20), str(i + 1),
                      fontname="helv", fontsize=8, color=(0.4, 0.4, 0.4))

def main():
    frags = load_frags()
    print("chapters:", [f["num"] for f in frags])
    pages = {}
    for _ in range(4):  # 目次のページ番号を入れると目次の長さが変わり得るので、安定するまで繰り返す
        doc = render(build_html(frags, pages))
        new = anchor_pages(doc)
        if new == pages:
            break
        pages = new
        doc.close()
    need = [chap_key(fr) for fr in frags] + [it["anchor"] for fr in frags for it in chap_items(fr)]
    miss = [x for x in need if x not in pages]
    if miss:
        print("ページが取れなかったアンカー:", miss[:10], len(miss))
    build_outline(doc, frags, pages)
    stamp_page_numbers(doc)
    doc.save(OUT_PDF + ".tmp", garbage=3, deflate=True)
    doc.close(); os.replace(OUT_PDF + ".tmp", OUT_PDF)
    d = pymupdf.open(OUT_PDF)
    nlinks = sum(len(pg.get_links()) for pg in d)
    print("pages:", d.page_count, "size MB:", round(os.path.getsize(OUT_PDF) / 1e6, 2),
          "outline entries:", len(d.get_toc()), "links:", nlinks)
    for fr in frags: print(f'  {fr["title"]}: p.{pages.get(chap_key(fr))}')

if __name__ == "__main__":
    main()
