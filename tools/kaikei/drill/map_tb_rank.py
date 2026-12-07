"""教科書（修了考査対策編）の章目次に載っている重要度（A／A～B／B／B～C／C／知識整理）を、ドリルの各問に対応づける。
入力: tb_toc_ranks.json（教科書の目次から抜き出した 見出し・ページ・重要度。extract_tb_rank.py で作成）, frag/order.json
出力: tb_rank.json  {"ch07": {"A-1": {"rank": "A～B", "head": "(4) 取得原価の配分"}, ...}, ...}
"""
import json, re, unicodedata, collections
tb = json.load(open("tb_toc_ranks.json"))
order = json.load(open("frag/order.json"))
N = lambda s: re.sub(r"★\d|\s|　", "", unicodedata.normalize("NFKC", s or ""))
# 目次の見出しが粗くて自動では決まらない問（問題の内容で教科書の見出しを指定）
OVERRIDE = {("ch22", "B-2"): "(2)潜在株式調整後1株当たり当期純利益の開示を行わない場合",
            ("ch22", "A-7"): "(1)潜在株式調整後1株当たり当期純利益"}
out, how = {}, collections.Counter()
for key, rows_o in order.items():
    ch = int(key[2:])
    rows = [t for t in tb if t["ch"] == ch]
    for r in rows_o:
        comps = [N(c) for c in (r.get("ronten") or "").split("›")][::-1]
        if (key, r["label"]) in OVERRIDE:
            comps = [N(OVERRIDE[(key, r["label"])])]
        hit = None
        for c in comps:
            if not c or c.startswith("第") and "節" in c[:4]:
                continue
            m = [t for t in rows if N(t["head"]) == c]
            if not m:
                m = [t for t in rows if len(N(t["head"])) >= 6 and (c.startswith(N(t["head"])) or N(t["head"]).startswith(c))]
                m = [t for t in m if len(N(t["head"])) == max(len(N(x["head"])) for x in m)]
            if m:
                try:
                    pg = int(r["tbpage"].split("-")[1])
                    le = [t for t in m if t["pg"] <= pg]
                    hit = max(le, key=lambda t: t["pg"]) if le else min(m, key=lambda t: abs(t["pg"] - pg))
                except Exception:
                    hit = m[0]
                how["head"] += 1; break
        if not hit:
            try:
                pg = int(r["tbpage"].split("-")[1])
                c = [t for t in rows if t["pg"] <= pg]
                hit = c[-1] if c else None; how["page"] += 1
            except Exception:
                pass
        out.setdefault(key, {})[r["label"]] = {"rank": hit["rank"] if hit else "?", "head": hit["head"] if hit else ""}
json.dump(out, open("tb_rank.json", "w"), ensure_ascii=False, indent=1)
print(how, collections.Counter(v["rank"] for d in out.values() for v in d.values()))
