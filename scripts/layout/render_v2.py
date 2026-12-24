#!/usr/bin/env python3
"""Render the JSON from place_v2.py --dump: courtyards, fanout/rework rings, pads, ratsnest.

    python3 scripts/layout/render_v2.py layout.json out.png [--scale 12] [--side F|B|both] [--labels]
            [--crop x0 y0 x1 y1] [--nets all|none|uwb]

System python3 + PIL.  Rings are the dashed red outlines (nothing may sit inside them); test pads on
B.Cu are drawn in blue (only with --side B or both).
"""
import argparse
import json
import math

from PIL import Image, ImageDraw, ImageFont


def mst(pts):
    n = len(pts)
    if n < 2:
        return []
    inT = [False] * n
    d = [1e18] * n
    par = [-1] * n
    d[0] = 0
    out = []
    for _ in range(n):
        u = min((i for i in range(n) if not inT[i]), key=lambda i: d[i])
        inT[u] = True
        if par[u] >= 0:
            out.append((par[u], u))
        for v in range(n):
            if not inT[v]:
                dd = math.hypot(pts[u][0] - pts[v][0], pts[u][1] - pts[v][1])
                if dd < d[v]:
                    d[v] = dd
                    par[v] = u
    return out


def color_for(net):
    n = net.split("/")[-1]
    if n.startswith(("UWB_CLK", "CLK", "TCXO")):
        return (220, 0, 0)
    if "RF" in n or n.startswith(("Net-(J2", "Net-(D2", "Net-(C20", "LTE", "GNSS")) or "_XTO" in n:
        return (200, 0, 200)
    if n.startswith(("UWB_", "A0_", "A1_", "A2_", "A3_")):
        return (0, 90, 220)
    if n.startswith("+"):
        return (240, 140, 0)
    return (0, 150, 70)


def dashed_rect(dr, r, col, P, dash=4):
    x0, y0 = P(r[0], r[1])
    x1, y1 = P(r[2], r[3])
    for (ax, ay, bx, by) in ((x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)):
        L = math.hypot(bx - ax, by - ay)
        n = max(1, int(L / (2 * dash)))
        for i in range(n):
            t0, t1 = (2 * i) / (2 * n), (2 * i + 1) / (2 * n)
            dr.line([(ax + (bx - ax) * t0, ay + (by - ay) * t0), (ax + (bx - ax) * t1, ay + (by - ay) * t1)],
                    fill=col, width=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("json")
    ap.add_argument("png")
    ap.add_argument("--scale", type=float, default=12.0)
    ap.add_argument("--side", default="F")
    ap.add_argument("--labels", action="store_true")
    ap.add_argument("--crop", type=float, nargs=4)
    ap.add_argument("--nets", default="all")
    a = ap.parse_args()
    d = json.load(open(a.json))
    ext = d["ext"]
    x0, y0, x1, y1 = a.crop if a.crop else (ext[0] - 12, ext[1] - 12, ext[2] + 12, ext[3] + 12)
    S = a.scale
    img = Image.new("RGB", (int((x1 - x0) * S), int((y1 - y0) * S)), (250, 250, 245))
    dr = ImageDraw.Draw(img, "RGBA")

    def P(x, y):
        return ((x - x0) * S, (y - y0) * S)

    dr.rectangle([P(ext[0], ext[1]), P(ext[2], ext[3])], outline=(0, 0, 0), width=2, fill=(236, 242, 236))
    try:
        font = ImageFont.load_default(size=max(8, int(S * 0.7)))
        bfont = ImageFont.load_default(size=max(10, int(S * 1.1)))
    except Exception:
        font = bfont = ImageFont.load_default()
    nets = {}
    show = {"F": ("F",), "B": ("B",), "both": ("F", "B")}[a.side]
    for ref, p in d["parts"].items():
        r = p["rect"]
        if p["side"] not in show:
            for num, x, y, net in p["pads"]:
                if net:
                    nets.setdefault(net, []).append((x, y))
            continue
        big = not p["sat"] and not ref.startswith("TP")
        if p["side"] == "B":
            col = (60, 110, 230, 110)
        elif big:
            col = (120, 120, 170, 80)
        else:
            col = (90, 90, 90, 70) if not p.get("dnp") else (200, 200, 200, 60)
        if p.get("ring") and p["kind"] in ("fine", "coarse", "module"):
            dashed_rect(dr, p["ring"], (220, 40, 40), P)
        dr.rectangle([P(r[0], r[1]), P(r[2], r[3])], outline=(60, 60, 60), fill=col)
        if a.labels or big:
            f = bfont if big and (r[2] - r[0]) > 4 else font
            dr.text(P(r[0] + 0.1, r[1] + 0.05), ref, fill=(0, 0, 0), font=f)
        for num, x, y, net in p["pads"]:
            dr.ellipse([P(x - 0.18, y - 0.18), P(x + 0.18, y + 0.18)], fill=(30, 100, 30))
            if net:
                nets.setdefault(net, []).append((x, y))
    if a.nets != "none":
        for net, pts in nets.items():
            if net == "GND":
                continue
            c = color_for(net)
            if a.nets == "uwb" and c not in ((220, 0, 0), (200, 0, 200), (0, 90, 220)):
                continue
            for i, j in mst(pts):
                dr.line([P(*pts[i]), P(*pts[j])], fill=c + (150,), width=1)
    dr.text(P(ext[0], ext[3] + 1), "%.1f x %.1f mm" % (ext[2] - ext[0], ext[3] - ext[1]), fill=(0, 0, 0), font=bfont)
    img.save(a.png)


if __name__ == "__main__":
    main()
