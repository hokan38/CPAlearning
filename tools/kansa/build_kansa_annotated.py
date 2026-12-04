"""監査 修了考査対策編①②の講義反映版（赤ペン注釈）を生成し、アウトラインを付ける。

アウトライン: 元PDFの 章 > 節 に、本文の小見出し（「１．」「２．」…）を第3階層として追加する。
使い方: python3 build_kansa_annotated.py <対策編1.pdf> <対策編2.pdf> <出力フォルダ>
"""
import glob, os, re, subprocess, sys
import pymupdf

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
BOOKS = [("k3", "監査実務_対策編1_講義反映版_アウトライン付き.pdf"),
         ("k4", "監査実務_対策編2_講義反映版_アウトライン付き.pdf")]
HEAD = re.compile(r"^[０-９0-9]{1,2}[．.]\s*\S")


def subheads(doc):
    out = []
    for pno, page in enumerate(doc):
        for b in page.get_text("dict")["blocks"]:
            for l in b.get("lines", []):
                sp = l["spans"]
                t = re.sub(r"\s+", " ", "".join(s["text"] for s in sp)).strip()
                if not t or not HEAD.match(t):
                    continue
                if "HGPGothicE" in sp[0]["font"] and 10.5 <= sp[0]["size"] <= 11.5:
                    t = re.sub(r"\s*〔[^〕]{1,4}〕\s*$", "", t).strip()
                    out.append((pno + 1, l["bbox"][1], t[:60]))
    return out


def merged_toc(src_doc):
    base = src_doc.get_toc()
    subs = subheads(src_doc)
    toc = []
    for i, (lvl, title, page) in enumerate(base):
        toc.append([lvl, title, page])
        nxt = base[i + 1][2] if i + 1 < len(base) else src_doc.page_count + 1
        if lvl == 2:  # 節の範囲内の小見出しを第3階層に
            for p, _, t in subs:
                if page <= p < nxt or (p == nxt and False):
                    toc.append([3, t, p])
    return toc


def main(src1, src2, outdir):
    srcs = {"k3": src1, "k4": src2}
    for key, name in BOOKS:
        plans = sorted(glob.glob(os.path.join(HERE, f"plan_kansa_{key}_*.json")))
        out = os.path.join(outdir, name)
        subprocess.run([sys.executable, os.path.join(TOOLS, "build_annotated.py"), srcs[key], out, *plans], check=True)
        src = pymupdf.open(srcs[key])
        doc = pymupdf.open(out)
        assert doc.page_count == src.page_count, (doc.page_count, src.page_count)
        toc = merged_toc(src)
        doc.set_toc(toc)
        doc.save(out + ".tmp", garbage=3, deflate=True)
        os.replace(out + ".tmp", out)
        print(out, doc.page_count, "pages,", len(toc), "outline entries,", len(plans), "plans")


if __name__ == "__main__":
    main(*sys.argv[1:4])
