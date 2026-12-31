#!/usr/bin/env python3
"""Current-loop proxy for every decoupling / bulk / hot-loop capacitor on the bay station.

For a cap that serves pin P of owner U (satellites_bay.json, role decap|bulk|rf_chain caps):
    loop = |P -> cap pad on P's net| + |cap GND pad -> nearest GND pad of U|     (mm, straight lines)
With In1.Cu solid GND 0.21 mm under F.Cu the real loop area is roughly loop x 0.21 mm plus the two vias,
so this is the number placement can change.  Hot-loop caps of the switchers are listed separately.

    PYTHONHASHSEED=0 <KiCad python> scripts/layout/loop_metrics.py [--pcb B] [--json out.json] [--top 25]
"""
import argparse
import json
import math
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
PCB = os.path.join(ROOT, "bay-station", "bay-station.kicad_pcb")
SATS = os.path.join(HERE, "satellites_bay.json")
HOT = {"C20", "C21", "C300", "C301", "C502", "C503", "C507", "C508", "C511", "C512", "C517", "C518"}


def pads(fp):
    out = []
    for p in fp.Pads():
        if not p.IsOnCopperLayer():
            continue
        q = p.GetPosition()
        out.append((p.GetNumber(), pcbnew.ToMM(q.x), pcbnew.ToMM(q.y), p.GetNetname()))
    return out


def padmap_of(board):
    """{ref: {"pads": [(num, x, y, net)], "value": str, "dnp": bool}} from a loaded board."""
    return {f.GetReference(): {"pads": pads(f), "value": f.GetValue(), "dnp": f.IsDNP()} for f in board.GetFootprints()}


def measure(pm, sats):
    """pm: padmap_of(board), or the same shape built from placement data (place_v3.py)."""
    rows = []
    for ref, v in sats.items():
        if ref not in pm or not ref.startswith("C") or pm[ref]["dnp"]:
            continue
        if v.get("role") not in ("decap", "bulk", "rf_chain", "filter"):
            continue
        owner = v["owner"]
        if owner not in pm or owner == "FREE":
            continue
        cp = pm[ref]["pads"]
        aft = v.get("after") or ""
        if aft.startswith("U") and aft in pm:      # cap of a satellite IC (e.g. the LNA LDO): measure to that IC
            owner = aft
            nets = {p[3] for p in cp} - {"GND"}
            pin = [p for p in pm[owner]["pads"] if p[3] in nets]
            op = pm[owner]["pads"]
        else:
            op = pm[owner]["pads"]
            pin = [p for p in op if p[0] == str(v["pin"])]
        if not pin:
            continue
        pin = pin[0]
        same = [p for p in cp if p[3] == pin[3]]
        gnd_c = [p for p in cp if p[3] == "GND"]
        gnd_o = [p for p in op if p[3] == "GND"]
        if not same or not gnd_c or not gnd_o:
            continue        # series / DC-block caps: no shunt loop
        a = min(math.hypot(p[1] - pin[1], p[2] - pin[2]) for p in same)
        b = min(math.hypot(g[1] - o[1], g[2] - o[2]) for g in gnd_c for o in gnd_o)
        rows.append({"cap": ref, "owner": owner, "pin": pin[0], "net": pin[3].split("/")[-1],
                     "value": pm[ref]["value"], "supply_mm": round(a, 2), "return_mm": round(b, 2),
                     "loop_mm": round(a + b, 2), "hot": ref in HOT})
    rows.sort(key=lambda r: -r["loop_mm"])
    return rows


def summary(rows):
    hot = [r for r in rows if r["hot"]]
    hf = [r for r in rows if not r["hot"] and r["value"].lower().replace(" ", "") in ("100nf", "1nf", "100pf", "10nf", "4.7nf", "220nf")]
    s = lambda rs: (round(sum(r["loop_mm"] for r in rs), 1), round(max([r["loop_mm"] for r in rs] or [0]), 2), len(rs))
    return {"all": s(rows), "hot": s(hot), "hf_decap": s(hf)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pcb", default=PCB)
    ap.add_argument("--dump", help="read poses from a place_v*.py --dump JSON instead of a board")
    ap.add_argument("--compare", help="earlier --json output: print per-cap change for caps in both")
    ap.add_argument("--json")
    ap.add_argument("--top", type=int, default=25)
    a = ap.parse_args()
    if a.dump:
        d = json.load(open(a.dump))
        pm = {r: {"pads": [tuple(p) for p in q["pads"]], "value": q["value"], "dnp": q["dnp"]} for r, q in d["parts"].items()}
    else:
        pm = padmap_of(pcbnew.LoadBoard(a.pcb))
    rows = measure(pm, json.load(open(SATS)))
    sm = summary(rows)
    print("loops (sum mm / worst mm / count): all %s  hot %s  HF decap %s" % (sm["all"], sm["hot"], sm["hf_decap"]))
    print("hot loops:")
    for r in rows:
        if r["hot"]:
            print("  %-5s %-6s %-4s pin %-3s %-14s supply %5.2f return %5.2f loop %5.2f" % (
                r["cap"], r["value"], r["owner"], r["pin"], r["net"], r["supply_mm"], r["return_mm"], r["loop_mm"]))
    print("worst %d:" % a.top)
    for r in rows[:a.top]:
        print("  %-5s %-6s %-4s pin %-3s %-14s supply %5.2f return %5.2f loop %5.2f" % (
            r["cap"], r["value"], r["owner"], r["pin"], r["net"], r["supply_mm"], r["return_mm"], r["loop_mm"]))
    if a.compare:
        old = {r["cap"]: r for r in json.load(open(a.compare))["rows"]}
        both = [r for r in rows if r["cap"] in old]
        s0 = sum(old[r["cap"]]["loop_mm"] for r in both)
        s1 = sum(r["loop_mm"] for r in both)
        h = [r for r in both if r["hot"] or r["cap"] in HOT]
        print("same %d caps: %.1f -> %.1f mm (%.0f %%); hot loops %.1f -> %.1f mm" % (
            len(both), s0, s1, 100 * (s1 - s0) / s0, sum(old[r["cap"]]["loop_mm"] for r in h), sum(r["loop_mm"] for r in h)))
        ch = sorted(both, key=lambda r: r["loop_mm"] - old[r["cap"]]["loop_mm"])
        print("  most improved: " + ", ".join("%s %.1f->%.1f" % (r["cap"], old[r["cap"]]["loop_mm"], r["loop_mm"]) for r in ch[:10]))
        print("  most worsened: " + ", ".join("%s %.1f->%.1f" % (r["cap"], old[r["cap"]]["loop_mm"], r["loop_mm"]) for r in ch[-10:][::-1]))
    if a.json:
        json.dump({"summary": sm, "rows": rows}, open(a.json, "w"), indent=1)


if __name__ == "__main__":
    main()
