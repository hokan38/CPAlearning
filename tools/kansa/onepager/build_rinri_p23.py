"""倫理規則 パート2・パート3「これだけ覚える」一覧を作る。

入力: rinri_p23/part2.md, rinri_p23/part3.md（セクションごとに ## 見出し + 「- 項目: 内容」形式）
出力: 職業倫理_パート2・3_これだけ覚える.pdf（アウトライン: パート > セクション）
"""
import html, os, re, subprocess
import pymupdf
from build_rinri import find_chrome

HERE = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.join(HERE, "rinri_p23")
HTML = os.path.join(SRC_DIR, "rinri_p23.html")
OUT = os.path.join(HERE, "職業倫理_パート2・3_これだけ覚える.pdf")

PARTS = [("part2.md", "パート2　組織所属の会員", "企業等で働く会計士（従業員・役員・業務委託契約者など）"),
         ("part3.md", "パート3　会計事務所等所属の会員", "監査法人・会計事務所で専門業務を提供する会計士（監査に限らない）")]
ORDER = ["基本原則", "阻害要因", "評価に関連する事項", "禁止・要求事項", "除去し得る対応策",
         "セーフガードとなり得る対応策", "その他覚えること"]
SHORT = {"評価に関連する事項": "評価に関連する事項", "禁止・要求事項": "禁止・要求事項",
         "除去し得る対応策": "除去し得る対応策", "セーフガードとなり得る対応策": "セーフガード",
         "その他覚えること": "その他"}

CSS = """
@page { size: A4; margin: 9mm 10mm 10mm; }
* { box-sizing: border-box; }
html, body { margin: 0; font-family: "Noto Sans CJK JP", sans-serif; color: #111; font-size: 8.9pt; line-height: 1.55; }
.cover h1 { font-size: 17pt; color: #1e3a5f; margin: 0 0 1mm; border-bottom: 3px solid #1e3a5f; padding-bottom: 1.5mm; }
.cover .sub { font-size: 8pt; color: #555; margin-bottom: 3mm; }
.how { background: #f3f5f8; border-radius: 2mm; padding: 2.5mm 3.5mm; font-size: 8.5pt; margin-bottom: 4mm; }
.how ol { margin: 1mm 0 0; padding-left: 5mm; } .how li { margin: .4mm 0; }
.part { break-before: page; }
.part h2 { font-size: 14.5pt; color: #fff; background: #1e3a5f; margin: 0 0 1mm; padding: 2mm 4mm; border-radius: 2mm; }
.part .pd { font-size: 8pt; color: #444; margin: 0 0 3mm 1mm; }
.sec { break-inside: auto; margin-bottom: 4.5mm; border: 1px solid #b8c3d1; border-radius: 2mm; overflow: hidden; }
.sh { background: #e8edf4; padding: 1.6mm 3mm; display: flex; align-items: baseline; gap: 2.5mm; break-after: avoid; }
.sh .no { font-weight: 900; font-size: 12pt; color: #1e3a5f; }
.sh .tt { font-weight: 700; font-size: 11pt; }
.sh .rk { font-weight: 700; font-size: 8pt; border: 1px solid #333; border-radius: 1mm; padding: 0 1.4mm; }
.sh .rk.A { background: #111; color: #fff; }
.sh .pg { margin-left: auto; font-size: 7.6pt; color: #555; }
.sec.hiA .sh { background: #fff2bf; }
table { width: 100%; border-collapse: collapse; }
tr { break-inside: avoid; }
td { border-top: 1px solid #d8dee6; padding: 1.5mm 2.5mm; vertical-align: top; }
td.k { width: 27mm; font-weight: 700; font-size: 8.2pt; color: #1e3a5f; background: #f7f9fb; }
td.k.ng { color: #8a1c2b; } td.k.ok { color: #15803d; }
ul, ol { margin: 0; padding-left: 4.6mm; } li { margin: 0 0 .5mm; }
li ul, li ol { margin-top: .4mm; }
.na { color: #888; }
b { font-weight: 700; }
"""


def esc(s):
    s = html.escape(s.strip())
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"「(.+?)」", r"「\1」", s)
    return s


def render_lines(lines):
    """lines: list of (indent, text, marker) -> nested html list."""
    out, stack = [], []
    for ind, text, mk in lines:
        tag = "ol" if mk == "num" else "ul"
        while stack and stack[-1][0] > ind:
            out.append(f"</li></{stack.pop()[1]}>")
        if not stack or stack[-1][0] < ind:
            out.append(f"<{tag}><li>{esc(text)}")
            stack.append((ind, tag))
        else:
            out.append(f"</li><li>{esc(text)}")
    while stack:
        out.append(f"</li></{stack.pop()[1]}>")
    return "".join(out)


def parse(md):
    secs, cur, item = [], None, None
    for raw in md.splitlines():
        if not raw.strip():
            continue
        m = re.match(r"^##\s+(.*)$", raw)
        if m:
            cur = {"head": m.group(1).strip(), "items": {}, "order": []}
            secs.append(cur)
            item = None
            continue
        if cur is None:
            continue
        m = re.match(r"^- \s*\**([^:：*]+?)\**\s*[:：]\s*(.*)$", raw)
        if m and not raw.startswith(" ") and any(m.group(1).startswith(k[:4]) for k in ORDER):
            key = next(k for k in ORDER if m.group(1).startswith(k[:4]))
            item = {"lead": m.group(2).strip(), "lines": []}
            cur["items"][key] = item
            cur["order"].append(key)
            continue
        if item is None:
            continue
        m = re.match(r"^(\s*)(?:[-*・]|\d+[.)．]|[（(]\d+[)）]|[①-⑳])\s*(.*)$", raw)
        if m:
            mk = "num" if re.match(r"^\s*(\d+[.)．]|[（(]\d+[)）]|[①-⑳])", raw) else "ul"
            item["lines"].append((len(m.group(1).replace("\t", "    ")), m.group(2), mk))
        else:
            item["lead"] += " " + raw.strip()
    return secs


def sec_html(s):
    head = s["head"]
    m = re.match(r"^(\d{3})\s*(.*?)\s*〔(.)〕\s*[（(]?(.*?)[)）]?$", head)
    no, title, rank, pg = (m.groups() if m else ("", head, "", ""))
    rk = {"Ａ": "A", "Ｂ": "B", "Ｃ": "C", "A": "A", "B": "B", "C": "C"}.get(rank, "－")
    rows = []
    for key in ORDER:
        it = s["items"].get(key)
        if not it:
            continue
        lead = it["lead"]
        body = ""
        if lead and lead not in ("", "記載なし"):
            body += f"<div>{esc(lead)}</div>"
        if it["lines"]:
            base = min(i for i, _, _ in it["lines"])
            body += render_lines([(i - base, t, mk) for i, t, mk in it["lines"]])
        if not body:
            body = '<span class="na">記載なし</span>'
        cls = "k ng" if key == "禁止・要求事項" else "k ok" if key in ("除去し得る対応策", "セーフガードとなり得る対応策") else "k"
        rows.append(f'<tr><td class="{cls}">{SHORT.get(key, key)}</td><td>{body}</td></tr>')
    hi = " hiA" if rk == "A" else ""
    return (f'<div class="sec{hi}"><div class="sh"><span class="no">{no}</span><span class="tt">{esc(title)}</span>'
            f'<span class="rk {rk}">{rk}</span><span class="pg">テキスト {esc(pg)}</span></div>'
            f'<table>{"".join(rows)}</table></div>')


def main():
    parts_html, outline = [], []
    for fn, name, desc in PARTS:
        secs = parse(open(os.path.join(SRC_DIR, fn), encoding="utf-8").read())
        outline.append((name, [re.match(r"^(\d{3}\s*[^〔（(]*)", s["head"]).group(1).strip() for s in secs]))
        parts_html.append(f'<section class="part"><h2>{name}</h2><div class="pd">{desc}</div>'
                          + "".join(sec_html(s) for s in secs) + "</section>")
    cover = """<div class="cover"><h1>倫理規則 パート2・パート3　これだけ覚える</h1>
<div class="sub">監査実務 修了考査対策編テキスト③ 第7章 第3節・第4節（⑦-20〜⑦-86）の内容を、セクションごとに試験で問われる6項目に整理</div>
<div class="how"><b>各セクションの6項目</b>（過去問の問われ方に対応）
<ol><li><b>基本原則</b>：どの原則の遵守が阻害されるか（例：利益相反→客観性）</li>
<li><b>阻害要因</b>：自己利益・自己レビュー・擁護・馴れ合い・不当なプレッシャーのどれか</li>
<li><b>評価に関連する事項</b>：阻害要因の水準を評価するときの考慮要素（令和6・7年度に出題）</li>
<li><b>禁止・要求事項</b>：「〜してはならない／〜しなければならない」と判断の流れ</li>
<li><b>除去し得る対応策</b>：状況そのものをなくす（辞退・関与をやめる 等）</li>
<li><b>セーフガード</b>：状況は残したまま許容可能な水準まで軽減する（レビュー・記録 等）</li></ol>
ランクはテキストの重要度（Ａが最重要。Ａのセクションは見出しを黄色にしている）。「記載なし」はテキストに該当の記述がない項目。</div></div>"""
    doc_html = f'<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8"><title>倫理規則 パート2・3</title><style>{CSS}</style></head><body>{cover}{"".join(parts_html)}</body></html>'
    open(HTML, "w", encoding="utf-8").write(doc_html)

    tmp = OUT + ".tmp.pdf"
    subprocess.run([find_chrome(), "--headless", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={tmp}", "file://" + HTML], check=True, capture_output=True)
    doc = pymupdf.open(tmp)
    texts = [re.sub(r"\s+", "", p.get_text()) for p in doc]
    toc, start = [[1, "使い方", 1]], 0
    for name, secs in outline:
        key = re.sub(r"\s+", "", name)
        pp = next(i for i in range(start, len(texts)) if key in texts[i])
        toc.append([1, name.replace("　", " "), pp + 1])
        start = pp
        for sname in secs:
            k = re.sub(r"\s+", "", sname)[:8]
            pg = next((i for i in range(start, len(texts)) if k in texts[i]), start)
            toc.append([2, sname, pg + 1])
            start = pg
    doc.set_toc(toc)
    doc.save(OUT, garbage=3, deflate=True)
    os.remove(tmp)
    print(OUT, doc.page_count, len(toc))


if __name__ == "__main__":
    main()
