"""倫理規則 パート2・3 事例集 PDF を作る。

入力: rinri_p23/cases_exam.md（本試験 令和3〜7年度・答練1の事例）
      rinri_p23/cases_text.md（テキスト③・問題集の事例＋見分け方）
出力: 職業倫理_パート2・3_事例集.pdf
"""
import html, os, re, subprocess
import pymupdf
from build_rinri import find_chrome

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "rinri_p23")
HTML = os.path.join(D, "cases.html")
OUT = os.path.join(HERE, "職業倫理_パート2・3_事例集.pdf")

P2 = ["200", "210", "220", "230", "240", "250", "260", "270"]
P3 = ["300", "310", "320", "321", "325", "330", "340", "350", "360", "380"]

CSS = """
@page { size: A4; margin: 9mm 10mm 10mm; }
* { box-sizing: border-box; }
html, body { margin: 0; font-family: "Noto Sans CJK JP", sans-serif; color: #111; font-size: 8.8pt; line-height: 1.55; }
h1 { font-size: 17pt; color: #1e3a5f; margin: 0 0 1mm; border-bottom: 3px solid #1e3a5f; padding-bottom: 1.5mm; }
.sub { font-size: 8pt; color: #555; margin-bottom: 3mm; }
.how { background: #f3f5f8; border-radius: 2mm; padding: 2.5mm 3.5mm; font-size: 8.5pt; margin-bottom: 3mm; }
.how ul { margin: 1mm 0 0; padding-left: 5mm; }
.chap { break-before: page; }
.chap > h2 { font-size: 14pt; color: #fff; background: #1e3a5f; margin: 0 0 3mm; padding: 2mm 4mm; border-radius: 2mm; }
.guide h3 { font-size: 11pt; color: #1e3a5f; border-left: 4px solid #1e3a5f; padding-left: 2mm; margin: 4mm 0 1.5mm; break-after: avoid; }
.guide ul { margin: 0; padding-left: 5mm; } .guide li { margin: 0 0 .8mm; }
.sec { margin-bottom: 4mm; }
.sh { background: #e8edf4; border-radius: 2mm; padding: 1.6mm 3mm; display: flex; align-items: baseline; gap: 2.5mm; margin-bottom: 2mm; break-after: avoid; }
.sh .no { font-weight: 900; font-size: 12pt; color: #1e3a5f; }
.sh .tt { font-weight: 700; font-size: 11pt; }
.grp { font-size: 8pt; font-weight: 700; color: #555; margin: 1.5mm 0 1mm; break-after: avoid; }
.card { border: 1px solid #c3ccd8; border-radius: 2mm; margin-bottom: 2.2mm; break-inside: avoid; overflow: hidden; }
.card.ex { border-color: #b45309; }
.ch { padding: 1.3mm 2.5mm; background: #f7f9fb; font-weight: 700; font-size: 9pt; line-height: 1.45; }
.card.ex .ch { background: #fff4e0; }
.tag { display: inline-block; font-size: 7.2pt; font-weight: 700; border-radius: 1mm; padding: 0 1.4mm; margin-right: 1.5mm; color: #fff; background: #64748b; vertical-align: 1px; }
.tag.ex { background: #b45309; }
table { width: 100%; border-collapse: collapse; }
td { border-top: 1px solid #e1e6ec; padding: 1mm 2.5mm; vertical-align: top; font-size: 8.4pt; }
td.k { width: 22mm; font-weight: 700; color: #1e3a5f; font-size: 7.8pt; }
td.k.ans { color: #15803d; } td.k.pt { color: #b45309; }
b { font-weight: 700; }
"""


def esc(s):
    s = html.escape(s.strip())
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)


def parse_text(md):
    secs, guide, cur, case = {}, [], None, None
    in_guide = False
    for line in md.splitlines():
        if line.startswith("## 見分け方"):
            in_guide = True
            continue
        if in_guide:
            guide.append(line)
            continue
        m = re.match(r"^## (\d{3}) (.+)$", line)
        if m:
            cur = m.group(1)
            secs[cur] = {"title": m.group(2).strip(), "cases": []}
            continue
        m = re.match(r"^#### 事例[:：]\s*(.+)$", line)
        if m and cur:
            case = {"head": m.group(1), "rows": []}
            secs[cur]["cases"].append(case)
            continue
        m = re.match(r"^- ([^:：]+)[:：]\s*(.*)$", line)
        if m and case is not None:
            case["rows"].append([m.group(1).strip(), m.group(2)])
        elif case is not None and line.strip() and line.strip() != "---" and case["rows"]:
            case["rows"][-1][1] += " " + line.strip()
    return secs, guide


def parse_exam(md):
    cases, case = [], None
    for line in md.splitlines():
        m = re.match(r"^### (.+)$", line)
        if m:
            case = {"src": m.group(1).strip(), "rows": []}
            cases.append(case)
            continue
        if line.startswith("## ") or line.startswith("# "):
            case = None
            continue
        m = re.match(r"^- ([^:：]+)[:：]\s*(.*)$", line)
        if m and case is not None and len(m.group(1)) <= 10:
            case["rows"].append([m.group(1).strip(), m.group(2)])
        elif case is not None and line.strip() and line.strip() != "---":
            if case["rows"]:
                case["rows"][-1][1] += " " + line.strip().lstrip("- ")
    return [c for c in cases if any(k == "事例" for k, _ in c["rows"])]


def guide_html(lines):
    out, depth = [], 0
    for line in lines:
        if not line.strip():
            continue
        m = re.match(r"^### (.+)$", line)
        if m:
            out.append("</li></ul>" * depth)
            depth = 0
            out.append(f"<h3>{esc(m.group(1))}</h3>")
            continue
        m = re.match(r"^(\s*)- (.*)$", line)
        if m:
            lvl = len(m.group(1)) // 2 + 1
            if lvl > depth:
                out.append("<ul><li>" * (lvl - depth))
            elif lvl < depth:
                out.append("</li></ul>" * (depth - lvl) + "</li><li>")
            else:
                out.append("</li><li>")
            depth = lvl
            out.append(esc(m.group(2)))
    out.append("</li></ul>" * depth)
    return '<div class="guide">' + "".join(out) + "</div>"


def card(head, rows, tag, ex):
    trs = []
    for k, v in rows:
        if k in ("事例",):
            continue
        cls = "k ans" if k.startswith("対処") else "k pt" if k.startswith("見分け") else "k"
        trs.append(f'<tr><td class="{cls}">{esc(k)}</td><td>{esc(v)}</td></tr>')
    t = f'<span class="tag{" ex" if ex else ""}">{esc(tag)}</span>'
    return f'<div class="card{" ex" if ex else ""}"><div class="ch">{t}{esc(head)}</div><table>{"".join(trs)}</table></div>'


def main():
    tsecs, guide = parse_text(open(os.path.join(D, "cases_text.md"), encoding="utf-8").read())
    ecases = parse_exam(open(os.path.join(D, "cases_exam.md"), encoding="utf-8").read())

    by_sec, appendix = {s: [] for s in P2 + P3}, []
    for c in ecases:
        gai = dict(c["rows"]).get("該当", "")
        nums = [n for n in re.findall(r"(?:セクション|／)\s*(\d{3})", gai) if n in by_sec]
        if nums and re.match(r"\s*パート[23]", gai):
            by_sec[nums[0]].append(c)
        else:
            appendix.append(c)

    def ex_card(c):
        rows = c["rows"]
        head = dict(rows).get("事例", "")
        src = c["src"].replace("年度", "")
        return card(head, [r for r in rows if r[0] != "該当"], src, True)

    def sec_block(no):
        s = tsecs[no]
        parts = [f'<div class="sec"><div class="sh"><span class="no">{no}</span><span class="tt">{esc(s["title"])}</span></div>']
        if by_sec[no]:
            parts.append('<div class="grp">■ 本試験・答練で出た事例</div>')
            parts += [ex_card(c) for c in by_sec[no]]
        parts.append('<div class="grp">■ テキスト・問題集の事例</div>')
        for c in s["cases"]:
            src = dict(c["rows"]).get("出典", "")
            tag = re.sub(r"textbook\s*", "テキスト", src).split("（")[0][:28]
            parts.append(card(c["head"], [r for r in c["rows"] if r[0] != "出典"], tag, False))
        parts.append("</div>")
        return "".join(parts)

    n_ex = sum(len(v) for v in by_sec.values())
    cover = f"""<h1>倫理規則 パート2・パート3　事例集</h1>
<div class="sub">本試験（令和3〜7年度 第九問・第十問）・答練1・テキスト③（⑦-20〜86）・問題集 職業倫理編から作成</div>
<div class="how"><b>使い方</b><ul>
<li>まず次の章「<b>見分け方</b>」で、問題文のどの言葉でセクションが決まるかを押さえる。</li>
<li>各セクションは、<b>オレンジ枠＝本試験・答練で実際に出た事例</b>（{n_ex}問）、<b>灰色枠＝テキスト・問題集の事例</b>の順。</li>
<li>各事例の行：<b>見分けるポイント</b>（オレンジ）→ 基本原則 → 阻害要因 → <b>対処・解答</b>（緑）。</li>
<li>本試験の模範解答は公表されていないため、本試験の解答は「テキストから導出 ⑦-xx」と表示（答練は模範解答に基づく）。</li>
<li>パート1・4Aに当たる本試験・答練の問題は、区別の練習用として巻末の付録に収録。</li></ul></div>"""

    body = [cover, '<section class="chap"><h2>見分け方（どのセクションか）</h2>' + guide_html(guide) + "</section>"]
    body.append('<section class="chap"><h2>パート2　組織所属の会員</h2>' + "".join(sec_block(n) for n in P2) + "</section>")
    body.append('<section class="chap"><h2>パート3　会計事務所等所属の会員</h2>' + "".join(sec_block(n) for n in P3) + "</section>")
    body.append('<section class="chap"><h2>付録　パート1・パート4Aの事例（区別用）</h2>'
                + "".join(card(dict(c["rows"]).get("事例", ""), c["rows"], c["src"].replace("年度", ""), True) for c in appendix)
                + "</section>")
    open(HTML, "w", encoding="utf-8").write(
        f'<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8"><title>倫理規則 パート2・3 事例集</title><style>{CSS}</style></head><body>{"".join(body)}</body></html>')

    tmp = OUT + ".tmp.pdf"
    subprocess.run([find_chrome(), "--headless", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={tmp}", "file://" + HTML], check=True, capture_output=True)
    doc = pymupdf.open(tmp)
    texts = [re.sub(r"\s+", "", p.get_text()) for p in doc]

    def find(key, start):
        k = re.sub(r"\s+", "", key)
        return next((i for i in range(start, len(texts)) if k in texts[i]), start)

    toc = [[1, "使い方", 1]]
    g = find("見分け方（どのセクションか）", 0); toc.append([1, "見分け方", g + 1])
    pos = g
    for name, nums in (("パート2　組織所属の会員", P2), ("パート3　会計事務所等所属の会員", P3)):
        pos = find(name, pos); toc.append([1, name.replace("　", " "), pos + 1])
        for n in nums:
            pos = find(n + tsecs[n]["title"][:6], pos)
            toc.append([2, f"{n} {tsecs[n]['title']}", pos + 1])
    pos = find("付録パート1・パート4Aの事例", pos); toc.append([1, "付録 パート1・4Aの事例", pos + 1])
    doc.set_toc(toc)
    doc.save(OUT, garbage=3, deflate=True)
    os.remove(tmp)
    print(OUT, doc.page_count, "exam cases:", n_ex, "appendix:", len(appendix),
          {k: len(v) for k, v in by_sec.items() if v})


if __name__ == "__main__":
    main()
