"""Rebuild display data from saved notebook output. Does not run TypeCare."""
import csv
import json
import re
from html import unescape
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
cells = json.loads((ROOT / "run-records/executed.ipynb").read_text())["cells"]


def grids(index):
    for output in cells[index]["outputs"]:
        html = "".join(output.get("data", {}).get("text/html", []))
        if "<tbody>" in html:
            body = html.split("<tbody>", 1)[1].split("</tbody>", 1)[0]
            yield [[unescape(v.strip()) for v in re.findall(r"<t[hd]\b[^>]*>(.*?)</t[hd]>", tr, re.S)]
                   for tr in re.findall(r"<tr>(.*?)</tr>", body, re.S)]


def save(name, headers, rows):
    with (ROOT / "results" / (name + ".csv")).open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)


main = []
for i, model in [(19, "TIGER"), (32, "TypeGen")]:
    for k, rb, ra, _, b, a, _ in next(grids(i)):
        main.append([model, 2687, k, *[float(v.rstrip("%")) for v in (rb, ra, b, a)]])
for label, table in zip(["TypeT5 annotation", "TypeT5 signature"], grids(44), strict=True):
    for ref, run in zip(table[::2], table[1::2], strict=True):
        assert ref[1] == "Authors" and run[1] == "Our rerun" and ref[2:4] == run[2:4]
        main.append([label, int(run[3]), run[2], *map(float, ref[4:6]+run[4:6])])
assert len(main) == 12
for model, n in [("TIGER",2687),("TypeGen",2687),("TypeT5 annotation",15224),("TypeT5 signature",7293)]:
    rows = [row for row in main if row[:2] == [model,n]]
    assert [r[2] for r in rows] == ["Top-1","Top-3","Top-5"]
    for col in zip(*(r[3:] for r in rows)):
        assert 0 <= col[0] <= col[1] <= col[2] <= 100
save("replication", ["model","n","metric","released_before","released_after","our_before","our_after"],main)

abl = [row[1:] for row in next(grids(54))]
logs = {}
for cell in [50,51]:
    log = "".join(cells[cell]["outputs"][0]["text"])
    for model,mode,kpis in re.findall(r"Saved: [^\n]*/(tiger|typegen|typet5)_(rerank|augment|both)\.json\nCompleted: [^\n]+\n((?:Top-[135]: [^\n]+\n?){3})",log):
        for k,b,a in re.findall(r"Top-(\d): ([\d.]+)% -> ([\d.]+)%",kpis):
            logs[model,mode,"Top-"+k] = (float(b),float(a))
assert len(logs) == 24 and len(abl) == 27
for model in ["Tiger","TypeGen","TypeT5"]:
    for mode in ["ReRank","Augment","Both"]:
        reused = (model,mode) == ("TypeT5","Both")
        rows = [r for r in abl if r[:2] == [model,mode + (" (reused)" if reused else "")]]
        assert [r[2] for r in rows] == ["Top-1","Top-3","Top-5"]
        outcomes = list(map(float,[r[5] for r in rows]))
        assert 0 <= outcomes[0] <= outcomes[1] <= outcomes[2] <= 100
        for m,config,k,n,p,a,gap,gain,source in rows:
            assert int(n) == (15224 if m == "TypeT5" else 2687)
            before,after = (next(r[5:] for r in main if r[0]=="TypeT5 annotation" and r[2]==k)
                            if reused else logs[m.lower(), mode.lower(),k])
            assert after == float(a) and abs(after-before-float(gain)) < 0.011
            assert abs(after-float(p)-float(gap)) < 0.011
            assert source == ("Earlier full replication" if reused else "Recovered execution log")
save("ablation",["model","configuration","metric","n","paper","observed","gap_pp","gain_pp","provenance"],abl)

rank = next(grids(22))
assert sum(int(r[1]) for r in rank) == 2687
assert all(sum(map(int,r[2:5]))==int(r[1]) for r in rank)
save("difficulty",["original_rank","n","improved","unchanged","worsened","top1_after"],rank)
_,total,fixed,lost,_ = next(grids(25))[0]
n, fixed, lost = map(int,(total,fixed,lost))
discordant = fixed+lost
p = min(1, 2*sum(comb(discordant,i) for i in range(min(fixed,lost)+1))/2**discordant)
assert n == 2687 and int(rank[0][4]) == lost and round(100*(int(rank[0][1])+fixed-lost)/n,1)==81.3
(ROOT/"results/paired.json").write_text(json.dumps(dict(n=n,fixed=fixed,lost=lost,net=fixed-lost,two_sided_exact_p=p),indent=2)+"\n")
print(f"Verified 12 main comparisons, 24 logged ablation scores, 3 reused scores and 5 rank groups. Paired p = {p:.4g}")
