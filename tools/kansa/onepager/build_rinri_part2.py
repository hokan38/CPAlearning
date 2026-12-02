"""パート2（組織所属の会員）覚えること一覧を PDF 化し、セクションごとのアウトラインを付ける。"""
import os, re, subprocess
import pymupdf
from build_rinri import find_chrome

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "rinri_part2.html")
OUT = os.path.join(HERE, "職業倫理_パート2_覚えること一覧.pdf")

SECTIONS = [("200", "概念的枠組みの適用"), ("210", "利益相反"), ("220", "情報の作成及び提供"),
            ("230", "十分な専門知識に基づく行動"), ("240", "金銭的利害"), ("250", "勧誘"),
            ("260", "違法行為への対応"), ("270", "違反のプレッシャー"), ("280", "タックス・プランニング")]


def main():
    tmp = OUT + ".tmp.pdf"
    subprocess.run([find_chrome(), "--headless", "--no-sandbox", "--disable-gpu",
                    "--no-pdf-header-footer", f"--print-to-pdf={tmp}", "file://" + SRC],
                   check=True, capture_output=True)
    doc = pymupdf.open(tmp)
    texts = [re.sub(r"\s+", "", p.get_text()) for p in doc]
    toc = [[1, "パート2 組織所属の会員 覚えること一覧", 1]]
    for no, name in SECTIONS:
        page = next((i for i, t in enumerate(texts) if re.search(no + r"[ABC－]", t)), 0)
        toc.append([2, f"{no} {name}", page + 1])
    doc.set_toc(toc)
    doc.save(OUT, garbage=3, deflate=True)
    os.remove(tmp)
    print(OUT, doc.page_count, [t[2] for t in toc])


if __name__ == "__main__":
    main()
