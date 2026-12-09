"""監査実務 修了考査対策編①（教科書1）の「覚えること一覧」PDFを作る。

入力: kansa1/part1a.md, part1b.md, part2.md, part3.md, part4.md
      （# 章 / ## 節 / ### 章-節-項 項目名〔重要度〕（ページ｜出題歴） / - ラベル: の下に箇条書き）
出力: 監査実務_教科書1_覚えること一覧.pdf（アウトライン: 章 > 節 > 項目）
"""
import html, os, re, subprocess
import pymupdf
from build_rinri import find_chrome

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "kansa1")
PARTS = ["part1a.md", "part1b.md", "part2.md", "part3.md", "part4.md"]
HTML = os.path.join(SRC, "kansa1_list.html")
OUT = os.path.join(HERE, "監査実務_教科書1_覚えること一覧.pdf")

ORDER = ["要点", "リスク・アサーション", "監査手続", "留意点", "試験での問われ方"]
LABEL = {"要点": "要点", "リスク・アサーション": "リスク・<br>アサーション", "監査手続": "監査手続",
         "留意点": "留意点", "試験での問われ方": "試験での<br>問われ方"}

CSS = """
@page { size: A4; margin: 10mm 11mm 11mm; }
* { box-sizing: border-box; }
html, body { margin: 0; font-family: "Noto Sans CJK JP", sans-serif; color: #111; font-size: 9.6pt; line-height: 1.6; }
.cover h1 { font-size: 18pt; margin: 0 0 1mm; border-bottom: 3px solid #111; padding-bottom: 1.5mm; }
.cover .sub { font-size: 8.6pt; color: #444; margin-bottom: 4mm; }
.how { border: 1px solid #999; border-radius: 2mm; padding: 2.5mm 3.5mm; font-size: 9pt; margin-bottom: 4mm; }
.how ul { margin: 1mm 0 0; padding-left: 5mm; }
.toc { font-size: 9pt; columns: 2; column-gap: 8mm; }
.toc .c { font-weight: 700; margin-top: 2mm; break-after: avoid; }
.toc .s { margin-left: 3mm; }
.chap { break-before: page; }
.chap > h2 { font-size: 15pt; margin: 0 0 2mm; padding: 1.5mm 0; border-bottom: 2.5px solid #111; }
h3.sec { font-size: 12pt; margin: 4mm 0 2mm; padding: 1mm 2.5mm; background: #eee; border-left: 4px solid #111; break-after: avoid; }
.item { margin-bottom: 4mm; border: 1px solid #aaa; border-radius: 2mm; overflow: hidden; }
.ih { padding: 1.6mm 3mm; display: flex; align-items: baseline; gap: 2.5mm; border-bottom: 1px solid #aaa; break-after: avoid; }
.ih .no { font-weight: 900; font-size: 10.5pt; }
.ih .tt { font-weight: 700; font-size: 11.5pt; }
.ih .rk { font-weight: 700; font-size: 8.5pt; border: 1px solid #111; border-radius: 1mm; padding: 0 1.6mm; }
.ih .rk.A { background: #111; color: #fff; }
.ih .meta { margin-left: auto; font-size: 8pt; color: #444; text-align: right; }
.ih .ex { font-weight: 700; color: #b00020; }
table { width: 100%; border-collapse: collapse; }
tr { break-inside: avoid; }
td { border-top: 1px solid #ddd; padding: 1.6mm 2.5mm; vertical-align: top; }
tr:first-child td { border-top: none; }
td.k { width: 26mm; font-weight: 700; font-size: 8.6pt; background: #f5f5f5; }
ul { margin: 0; padding-left: 4.6mm; } li { margin: 0 0 .6mm; }
li ul { margin-top: .4mm; }
b { font-weight: 700; }
"""


def esc(s):
    s = html.escape(s.strip())
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)


def render_lines(lines):
    out, stack = [], []
    for ind, text in lines:
        while stack and stack[-1] > ind:
            out.append("</li></ul>")
            stack.pop()
        if not stack or stack[-1] < ind:
            out.append(f"<ul><li>{esc(text)}")
            stack.append(ind)
        else:
            out.append(f"</li><li>{esc(text)}")
    while stack:
        out.append("</li></ul>")
        stack.pop()
    return "".join(out)


HEAD_RE = re.compile(r"^###\s+(\d+-\d+-\d+補?)\s+(.*?)\s*〔(.*?)〕\s*(?:[（(](.*)[)）])?\s*$")


def parse(md, doc):
    item = lab = None
    for raw in md.splitlines():
        if not raw.strip():
            continue
        if raw.startswith("# "):
            doc.append({"chap": raw[2:].strip(), "secs": []}); continue
        if raw.startswith("## "):
            doc[-1]["secs"].append({"sec": raw[3:].strip(), "items": []}); item = None; continue
        m = HEAD_RE.match(raw)
        if m:
            no, title, rank, meta = m.groups()
            page, _, exam = (meta or "").partition("｜")
            item = {"no": no, "title": title, "rank": rank, "page": page.strip(), "exam": exam.strip(), "labels": {}}
            doc[-1]["secs"][-1]["items"].append(item); lab = None; continue
        if raw.startswith("###"):
            raise SystemExit(f"見出しの形式が違う: {raw}")
        if item is None:
            continue
        m = re.match(r"^- \s*\**([^:：*]+?)\**\s*[:：]\s*(.*)$", raw)
        if m and m.group(1).strip() in ORDER:
            lab = m.group(1).strip()
            item["labels"][lab] = {"lead": m.group(2).strip(), "lines": []}
            continue
        if lab is None:
            continue
        m = re.match(r"^(\s*)[-*・]\s*(.*)$", raw)
        if m:
            item["labels"][lab]["lines"].append((len(m.group(1)), m.group(2)))
        else:
            item["labels"][lab]["lead"] += " " + raw.strip()
    return doc


def item_html(it, anchor):
    rk = it["rank"].replace("Ａ", "A").replace("Ｂ", "B").replace("－", "−").replace("-", "−")
    rows = []
    for k in ORDER:
        v = it["labels"].get(k)
        if not v:
            continue
        body = f"<div>{esc(v['lead'])}</div>" if v["lead"] else ""
        if v["lines"]:
            base = min(i for i, _ in v["lines"])
            body += render_lines([(i - base, t) for i, t in v["lines"]])
        rows.append(f'<tr><td class="k">{LABEL[k]}</td><td>{body}</td></tr>')
    exam = f'<span class="ex">{esc(it["exam"])}</span><br>' if it["exam"] else ""
    cls = "A" if rk == "A" else ""
    return (f'<div class="item" id="{anchor}"><div class="ih"><span class="no">{it["no"]}</span>'
            f'<span class="tt">{esc(it["title"])}</span><span class="rk {cls}">{rk}</span>'
            f'<span class="meta">{exam}テキスト {esc(it["page"])}</span></div><table>{"".join(rows)}</table></div>')


def build():
    doc = []
    for fn in PARTS:
        p = os.path.join(SRC, fn)
        if os.path.exists(p):
            parse(open(p, encoding="utf-8").read(), doc)
    body, toc = [], []
    n_items = 0
    for ci, c in enumerate(doc):
        body.append(f'<section class="chap" id="c{ci}"><h2>{esc(c["chap"])}</h2>')
        toc.append(f'<div class="c">{esc(c["chap"])}</div>')
        for si, s in enumerate(c["secs"]):
            body.append(f'<h3 class="sec" id="c{ci}s{si}">{esc(s["sec"])}</h3>')
            toc.append(f'<div class="s">{esc(s["sec"])}（{len(s["items"])}項目）</div>')
            for ii, it in enumerate(s["items"]):
                body.append(item_html(it, f"c{ci}s{si}i{ii}"))
                n_items += 1
        body.append("</section>")
    cover = f"""<div class="cover"><h1>監査実務 教科書1　覚えること一覧</h1>
<div class="sub">CPA会計学院 監査実務テキスト 修了考査対策編①（項目別監査手続Ⅱ・その他の諸論点Ⅲ）｜重要度A・B（B−含む）の{n_items}項目｜重要度Cは省略</div>
<div class="how"><b>見方</b><ul>
<li>各項目は「要点／リスク・アサーション／監査手続／留意点／試験での問われ方」に整理（該当のない欄は省略）。</li>
<li>右上の赤字は教科書に記載の本試験の出題年度。黒地の<b>A</b>は重要度A。</li>
<li>「試験での問われ方」は講義の講師コメントと出題歴から要約。太字は答案に入れたいキーワード。</li>
</ul></div>
<div class="toc">{''.join(toc)}</div></div>"""
    page = f'<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8"><style>{CSS}</style></head><body>{cover}{"".join(body)}</body></html>'
    open(HTML, "w", encoding="utf-8").write(page)
    subprocess.run([find_chrome(), "--headless", "--disable-gpu", "--no-sandbox", "--no-pdf-header-footer",
                    f"--print-to-pdf={OUT}", HTML], check=True, capture_output=True)
    d = pymupdf.open(OUT)
    names = {k: v["page"] + 1 for k, v in d.resolve_names().items() if isinstance(v, dict) and v.get("page", -1) >= 0}
    outline = []
    for ci, c in enumerate(doc):
        outline.append([1, c["chap"], names.get(f"c{ci}", 1)])
        for si, s in enumerate(c["secs"]):
            outline.append([2, re.sub(r"[（(].*$", "", s["sec"]), names.get(f"c{ci}s{si}", 1)])
            for ii, it in enumerate(s["items"]):
                outline.append([3, f'{it["no"]} {it["title"]}〔{it["rank"]}〕', names.get(f"c{ci}s{si}i{ii}", 1)])
    d.set_toc(outline)
    for i in range(1, d.page_count):
        pg = d[i]
        pg.insert_text((pg.rect.width / 2 - 6, pg.rect.height - 14), str(i + 1), fontname="helv", fontsize=7.5, color=(.4, .4, .4))
    d.save(OUT + ".tmp", garbage=3, deflate=True)
    d.close()
    os.replace(OUT + ".tmp", OUT)
    print("items:", n_items, "outline:", len(outline), "pages:", pymupdf.open(OUT).page_count)


if __name__ == "__main__":
    build()
