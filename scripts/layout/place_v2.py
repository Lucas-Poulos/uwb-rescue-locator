#!/usr/bin/env python3
"""Bay-station placement v2: rework-friendly clusters, packed small.  Placement only, no routing.

Run with KiCad 10's bundled python (the only one with pcbnew):

    PYTHONHASHSEED=0 /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 \
        scripts/layout/place_v2.py [--w 70 | --w0 62] [--pcb B] [--dump /scratch/layout_v2.json] [--no-save]
    .../python3 scripts/layout/place_v2.py --from-json /scratch/layout_v2.json   # apply a reviewed dump exactly

PYTHONHASHSEED=0 makes the packing reproducible (tie-breaks iterate sets of net names).

What it does, in order
  1. Unplaces everything: every footprint is re-seated by this script, the old Edge.Cuts outline and
     every board-level zone (old routing tie/cut-out areas) are deleted.  The board outline is NOT drawn:
     it is decided after placement.
  2. Builds one cluster per anchor part (IC, module, connector, inductor ...).  Each anchor gets a
     fanout/rework ring, computed from its own pads (see ring_for()):
        fine pitch (< 0.8 mm):  stub ~= pad length, then a staggered second via row, via radius, clearance
        coarse pitch:           stub ~= half a pad length, one via row
        LGA modules:            1.5 mm hot-air margin around the courtyard
     Nothing is placed inside a ring.  Satellites (the passives/ESD/LEDs that serve a pin, from
     satellites_bay.json) are placed just outside it, nearest their pin, smallest decoupling cap first,
     chain parts (after=...) next to their predecessor.  Satellite-to-satellite courtyard gap PP_GAP.
  3. The four DW3210 clusters carry their RF chain (RF1 -> 2.0 pF -> 0R -> MS-156C3 -> ESD -> SMA) from a
     fixed template, so the four paths are identical; SMA on the outer edge of each cluster.
  4. Floorplan: the UWB 2 x 2 array is laid out explicitly (A1 NW, A3 NE, A0 SW, A2 SE: the only slot
     order whose cyclic order matches the buffer outputs, so the clock runs on F.Cu without crossings);
     the clock buffer pose is searched for equal buffer -> R -> C -> XTI paths with no crossings; then the
     four corner holes, the east-edge connectors, the BT840 (antenna on the north edge), the nRF9151 and
     its GNSS/LTE front ends (pulled to their RF pins); every other cluster is placed by a greedy search
     that minimises (weighted wirelength to what is already placed) + LAMBDA * (growth of the bounding
     box), with the switcher hot loops kept GNSS_KEEP from the GNSS LNA.  Collision is part outline
     against part outline, not cluster boxes.
  5. Test pads go on B.Cu, near their nets, clear of fine-pitch fanout rings, the no-copper parts and
     every through-hole part.
  6. Rule areas that belong to parts are re-created: DW3210 body keep-outs (F.Cu + In1.Cu) and the BT840
     antenna keep-out (all copper layers).

Stackup intent (for the router later, not used here): F.Cu / B.Cu controlled-impedance 50 ohm and fanout,
In1 / In4 solid GND, In2 / In3 slower signals; clocks on F.Cu; orthogonal routing.
"""
import argparse
import json
import math
import os
import re
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pcbutil import save_board  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
PCB = os.path.join(ROOT, "bay-station", "bay-station.kicad_pcb")
SATS = os.path.join(HERE, "satellites_bay.json")

# ---------------------------------------------------------------------------- rules (mm)
PP_GAP = 0.5          # satellite courtyard to satellite courtyard (tweezers / iron access)
SAT_GAP = 0.25        # satellite courtyard to a ring edge (the ring already holds the fanout)
CLUSTER_GAP = 1.0     # between cluster envelopes
VIA_D = 0.45          # fanout via (0.45 / 0.2, in the .kicad_pro via list)
VIA_STAGGER = 0.65    # second via row for fine pitch
VIA_CLR = 0.25        # via edge to the nearest part
MODULE_MARGIN = 1.5   # hot-air margin around LGA modules
CONN_MARGIN = 0.5
GRID = 0.25
CGRID = 0.5           # cluster placement grid
LAMBDA = 0.4          # mm of weighted wire per mm^2 of bbox growth
TP_PITCH = 2.54
GNSS_KEEP = 12.0      # mm, edge to edge, switcher hot-loop cluster to GNSS LNA / u.FL cluster (engineering guess)

MODULES = {"U3", "U20", "U23"}
FIXED_EDGE = {"J1", "J2", "J500", "J501"}


# ---------------------------------------------------------------------------- geometry
def rot_pt(x, y, rot):
    r = int(round(rot)) % 360
    if r == 0:
        return x, y
    if r == 90:
        return y, -x
    if r == 180:
        return -x, -y
    if r == 270:
        return -y, x
    a = math.radians(rot)
    return x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a)


def rot_rect(r, rot, dx=0.0, dy=0.0):
    pts = [rot_pt(a, b, rot) for a, b in ((r[0], r[1]), (r[2], r[1]), (r[0], r[3]), (r[2], r[3]))]
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return (min(xs) + dx, min(ys) + dy, max(xs) + dx, max(ys) + dy)


def grow(r, g):
    return (r[0] - g, r[1] - g, r[2] + g, r[3] + g)


def overlap(a, b):
    return a[0] < b[2] - 1e-6 and b[0] < a[2] - 1e-6 and a[1] < b[3] - 1e-6 and b[1] < a[3] - 1e-6


def union(rs):
    return (min(r[0] for r in rs), min(r[1] for r in rs), max(r[2] for r in rs), max(r[3] for r in rs))


def snap(v, g=GRID):
    return round(v / g) * g


def parse_value(v):
    m = re.match(r"\s*([\d.]+)\s*([pnumkKM]?)", v or "")
    if not m:
        return 1e9
    mult = {"p": 1e-12, "n": 1e-9, "u": 1e-6, "m": 1e-3, "k": 1e3, "K": 1e3, "M": 1e6, "": 1.0}[m.group(2)]
    try:
        return float(m.group(1)) * mult
    except ValueError:
        return 1e9


# ---------------------------------------------------------------------------- parts
class Part:
    def __init__(self, fp):
        self.fp = fp
        self.ref = fp.GetReference()
        self.value = fp.GetValue()
        self.fpname = str(fp.GetFPID().GetLibItemName())
        fp.SetOrientationDegrees(0)
        if fp.GetLayer() != pcbnew.F_Cu:
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM) if hasattr(pcbnew, "FLIP_DIRECTION_TOP_BOTTOM") else fp.Flip(fp.GetPosition(), False)
            fp.SetOrientationDegrees(0)
        pos = fp.GetPosition()
        self.pads = []   # (num, dx, dy, w, h, net)
        for pad in fp.Pads():
            if not pad.IsOnCopperLayer():
                continue
            p = pad.GetPosition()
            sz = pad.GetSize()
            if hasattr(pad, "GetSize") and abs(pad.GetOrientationDegrees() - fp.GetOrientationDegrees()) % 180 == 90:
                w, h = pcbnew.ToMM(sz.y), pcbnew.ToMM(sz.x)
            else:
                w, h = pcbnew.ToMM(sz.x), pcbnew.ToMM(sz.y)
            net = pad.GetNetname()
            if net.startswith("unconnected-"):
                net = ""
            self.pads.append((pad.GetNumber(), pcbnew.ToMM(p.x - pos.x), pcbnew.ToMM(p.y - pos.y), w, h, net))
        cy = fp.GetCourtyard(pcbnew.F_CrtYd)
        bb = cy.BBox() if cy.OutlineCount() else fp.GetBoundingBox(False)
        self.cy = (pcbnew.ToMM(bb.GetLeft() - pos.x), pcbnew.ToMM(bb.GetTop() - pos.y),
                   pcbnew.ToMM(bb.GetRight() - pos.x), pcbnew.ToMM(bb.GetBottom() - pos.y))
        self.dnp = fp.IsDNP()
        self.tht = any(pad.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH) for pad in fp.Pads())
        self.x = self.y = None
        self.rot = 0
        self.side = "F"
        self.ring = self.cy       # local ring rect (anchors)
        self.ring_kind = "none"

    def pad(self, num):
        for p in self.pads:
            if p[0] == num:
                return p
        return None

    def nets(self):
        return {p[5] for p in self.pads if p[5]}

    def wpads(self, x=None, y=None, rot=None):
        x = self.x if x is None else x
        y = self.y if y is None else y
        rot = self.rot if rot is None else rot
        out = []
        for num, dx, dy, w, h, net in self.pads:
            rx, ry = rot_pt(dx, dy, rot)
            out.append((num, x + rx, y + ry, net))
        return out

    def wrect(self, x=None, y=None, rot=None):
        return rot_rect(self.cy, self.rot if rot is None else rot,
                        self.x if x is None else x, self.y if y is None else y)

    def wring(self, x=None, y=None, rot=None):
        return rot_rect(self.ring, self.rot if rot is None else rot,
                        self.x if x is None else x, self.y if y is None else y)


def pad_pitch(part):
    pts = [(p[1], p[2]) for p in part.pads]
    best = 99.0
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            d = math.hypot(pts[i][0] - pts[j][0], pts[i][1] - pts[j][1])
            if 0.2 < d < best:
                best = d
    return best


def ring_for(part):
    """Local ring rect: the area kept free of other parts for fanout and rework."""
    ref = part.ref
    if ref in MODULES:
        part.ring_kind = "module"
        return grow(part.cy, MODULE_MARGIN)
    if re.match(r"(U|Q)\d", ref) and len(part.pads) >= 3:
        pitch = pad_pitch(part)
        lens = sorted(max(p[3], p[4]) for p in part.pads)
        plen = min(lens[len(lens) // 2], 1.0)
        xs0 = min(p[1] - p[3] / 2 for p in part.pads)
        xs1 = max(p[1] + p[3] / 2 for p in part.pads)
        ys0 = min(p[2] - p[4] / 2 for p in part.pads)
        ys1 = max(p[2] + p[4] / 2 for p in part.pads)
        if pitch < 0.8:
            part.ring_kind = "fine"
            g = plen + VIA_STAGGER + VIA_D / 2 + VIA_CLR
        else:
            part.ring_kind = "coarse"
            g = plen / 2 + VIA_D / 2 + VIA_CLR + 0.1
        r = (xs0 - g, ys0 - g, xs1 + g, ys1 + g)
        return union([r, grow(part.cy, 0.0)])
    part.ring_kind = "conn"
    if re.match(r"J2[0-3]$", ref):      # SMA: courtyard only
        return part.cy
    return grow(part.cy, CONN_MARGIN)


# ---------------------------------------------------------------------------- cluster
class Cluster:
    """Anchor at local (0,0,rot 0) + slaved anchors + satellites, in the cluster frame."""

    def __init__(self, name, members):
        self.name = name
        self.members = members        # {ref: (x, y, rot)} local poses of anchors
        self.sats = {}                # {ref: (x, y, rot)} local poses of satellites
        self.env = None               # local envelope rect
        self.rects = []               # local per-part keep rects (rings for anchors, courtyard+gap for satellites)
        self.X = self.Y = None
        self.R = 0
        self.fixed_rot = None

    def all_local(self):
        d = dict(self.members)
        d.update(self.sats)
        return d

    def world_env(self, X=None, Y=None, R=None):
        return rot_rect(self.env, self.R if R is None else R, self.X if X is None else X, self.Y if Y is None else Y)

    def world_rects(self, X=None, Y=None, R=None):
        X = self.X if X is None else X
        Y = self.Y if Y is None else Y
        R = self.R if R is None else R
        return [rot_rect(r, R, X, Y) for r in (self.rects or [self.env])]


def local_obstacles(cl, parts):
    obs = []
    for ref, (x, y, r) in cl.members.items():
        obs.append(("ring", ref, rot_rect(parts[ref].ring, r, x, y)))
    for ref, (x, y, r) in cl.sats.items():
        obs.append(("sat", ref, grow(rot_rect(parts[ref].cy, r, x, y), PP_GAP / 2)))
    return obs


def outward(part, pin):
    """Unit vector from the part centre out through the side the pin is on (local frame)."""
    p = part.pad(pin)
    if p is None:
        return (0.0, 1.0)
    x0, y0, x1, y1 = part.cy
    dx, dy = p[1], p[2]
    cand = [(dx - x0, (-1, 0)), (x1 - dx, (1, 0)), (dy - y0, (0, -1)), (y1 - dy, (0, 1))]
    return min(cand)[1]


def seat(part, target_xy, net, obs, prefer_dir=None, radius=8.0, rots=(0, 90, 180, 270), avoid=None):
    """Best (x, y, rot) for a 2..n pad part so its pad on `net` is nearest target_xy, collision-free."""
    tx, ty = target_xy
    cands = []
    step = GRID
    n = int(radius / step)
    padnet = [p for p in part.pads if p[5] == net] or part.pads[:1]
    for rot in rots:
        offs = [rot_pt(p[1], p[2], rot) for p in padnet]
        for i in range(-n, n + 1):
            for j in range(-n, n + 1):
                x = snap(tx + i * step)
                y = snap(ty + j * step)
                d = min(math.hypot(x + ox - tx, y + oy - ty) for ox, oy in offs)
                c = d + 0.15 * math.hypot(x - tx, y - ty)
                if prefer_dir is not None:
                    back = (x - tx) * prefer_dir[0] + (y - ty) * prefer_dir[1]
                    if back < -0.3:
                        c += 1.5 + 0.5 * (-back)
                cands.append((c, x, y, rot))
    cands.sort()
    for c, x, y, rot in cands:
        r = rot_rect(part.cy, rot, x, y)
        rg = grow(r, PP_GAP / 2)
        ok = True
        for kind, ref, o in obs:
            if kind == "ring":
                if overlap(grow(r, SAT_GAP), o):
                    ok = False
                    break
            elif overlap(rg, o):
                ok = False
                break
        if ok and avoid is not None and any(overlap(r, a) for a in avoid):
            ok = False
        if ok:
            return x, y, rot, c
    return None


def solve_cluster(cl, parts, sats, log):
    """Place every satellite owned by a member of the cluster, in the cluster frame."""
    mine = {s: v for s, v in sats.items() if v["owner"] in cl.members and s not in cl.sats}
    placed = set(cl.sats)

    def depth(s):
        d = 0
        while sats[s].get("after") and d < 20:
            s = sats[s]["after"]
            d += 1
        return d

    def keyf(s):
        v = mine[s]
        return (v.get("priority", 3), depth(s), parse_value(parts[s].value) if s.startswith("C") else 0, s)

    queue = sorted(mine, key=keyf)
    guard = 0
    while queue and guard < 10000:
        guard += 1
        s = queue.pop(0)
        v = mine[s]
        aft = v.get("after")
        if aft and aft in mine and aft not in placed:
            queue.append(s)
            continue
        owner = v["owner"]
        ox, oy, orot = cl.members[owner]
        op = parts[owner]
        pin = op.pad(str(v["pin"]))
        part = parts[s]
        obs = local_obstacles(cl, parts)
        if aft and aft in cl.sats:
            ax, ay, ar = cl.sats[aft]
            ap = parts[aft]
            shared = (part.nets() & ap.nets()) - {"GND"}
            net = next(iter(shared)) if shared else next(iter(part.nets() - {"GND"}), "")
            tpad = [p for p in ap.pads if p[5] == net] or ap.pads
            px, py = rot_pt(tpad[0][1], tpad[0][2], ar)
            target = (ax + px, ay + py)
            pdx, pdy = rot_pt(*outward(op, str(v["pin"])), orot) if pin else (0, 1)
            res = seat(part, target, net, obs, prefer_dir=(pdx, pdy))
        else:
            if pin is None:
                log.append("WARN %s: owner %s has no pad %s" % (s, owner, v["pin"]))
                continue
            px, py = rot_pt(pin[1], pin[2], orot)
            target = (ox + px, oy + py)
            net = pin[5] if pin[5] in part.nets() else next(iter(part.nets() - {"GND"}), pin[5])
            pdx, pdy = rot_pt(*outward(op, str(v["pin"])), orot)
            res = seat(part, target, net, obs, prefer_dir=(pdx, pdy))
        if res is None:
            res = seat(part, target, net, obs, radius=16.0)
        if res is None:
            log.append("FAIL %s (owner %s) could not be seated" % (s, owner))
            continue
        x, y, rot, c = res
        cl.sats[s] = (x, y, rot)
        placed.add(s)
    rects = [rot_rect(parts[r].ring, ro, x, y) for r, (x, y, ro) in cl.members.items()]
    rects += [grow(rot_rect(parts[r].cy, ro, x, y), PP_GAP / 2) for r, (x, y, ro) in cl.sats.items()]
    cl.env = union(rects)
    cl.rects = rects              # per-part outlines: other clusters may tuck into the envelope's empty corners


# ---------------------------------------------------------------------------- DW3210 RF chain template
def rf_template(n, ring_y1):
    """Local poses (U4-frame, chip rot 0, RF pins facing +y) of the anchor's RF chain parts.

    Stacked outward from the fanout ring edge ring_y1 with PP_GAP between courtyards:
    2.0 pF (0402, +-0.95) -> 0R (0402, +-0.975) -> MS-156C3 (+-1.75) -> ESD (+-0.49) -> SMA (in-board
    courtyard 5.64 deep from its origin, which is the board edge)."""
    c = "C%d" % (47 + 8 * n)
    sh = "C%d" % (200 + 2 * n)
    r0 = "R%d" % (220 + n)
    sw = "J%d" % (24 + n)
    esd = "D%d" % (20 + n)
    sma = "J%d" % (20 + n)
    t2 = "R%d" % (33 + n)
    x = 1.0                       # RF1 pin 18 x
    up = lambda v: math.ceil(v / 0.05 - 1e-6) * 0.05
    y_c = up(ring_y1 + SAT_GAP + 0.95)
    y_r = up(y_c + 0.95 + PP_GAP + 0.975)
    y_sw = up(y_r + 0.975 + PP_GAP + 1.75)
    y_esd = up(y_sw + 1.75 + PP_GAP + 0.49)
    y_sma = up(y_esd + 0.49 + PP_GAP + 5.64)
    sats = {
        c: (x, y_c, 270),
        r0: (x, y_r, 270),
        sh: (x + 1.95, round((y_c + y_r) / 2, 2), 0),
        esd: (x + 0.35, y_esd, 180),
        t2: (-1.0, y_c, 270),     # RF2 pin 13 49R9
    }
    members = {sw: (x, y_sw, 270), sma: (x, y_sma, 180)}
    return members, sats


# ---------------------------------------------------------------------------- floorplan helpers
class Floor:
    def __init__(self, parts, clusters):
        self.parts = parts
        self.cl = clusters
        self.placed = []

    def put(self, name, R, x0=None, x1=None, xc=None, y0=None, y1=None, yc=None, X=None, Y=None):
        c = self.cl[name]
        e = rot_rect(c.env, R)
        if X is None:
            X = (x0 - e[0]) if x0 is not None else (x1 - e[2]) if x1 is not None else (xc - (e[0] + e[2]) / 2)
        if Y is None:
            Y = (y0 - e[1]) if y0 is not None else (y1 - e[3]) if y1 is not None else (yc - (e[1] + e[3]) / 2)
        c.X, c.Y, c.R = snap(X), snap(Y), R
        self.placed.append(name)
        return c.world_env()

    def env(self, name):
        return self.cl[name].world_env()

    def bbox(self, names=None):
        names = self.placed if names is None else names
        return union([self.env(n) for n in names])

    def free(self, r, ignore=()):
        return self.free_rects(r, [r], ignore)

    def free_rects(self, env, rects, ignore=()):
        """True if no rect in `rects` comes within CLUSTER_GAP of any part of a placed cluster.
        Envelopes are only a pre-filter: the test is part outline against part outline."""
        g = CLUSTER_GAP / 2
        genv = grow(env, g)
        for n in self.placed:
            if n in ignore:
                continue
            c = self.cl[n]
            if not overlap(genv, grow(c.world_env(), g)):
                continue
            theirs = [grow(q, g) for q in c.world_rects() if overlap(genv, grow(q, g))]
            for a in rects:
                ga = grow(a, g)
                for q in theirs:
                    if overlap(ga, q):
                        return False
        return True


def world_pads_of_cluster(c, parts, X=None, Y=None, R=None):
    X = c.X if X is None else X
    Y = c.Y if Y is None else Y
    R = c.R if R is None else R
    out = []
    for ref, (x, y, r) in c.all_local().items():
        wx, wy = rot_pt(x, y, R)
        for num, px, py, net in parts[ref].wpads(wx + X, wy + Y, (r + R) % 360):
            out.append((ref, num, px, py, net))
    return out


def net_weight(net):
    if not net or net == "GND":
        return 0.0
    n = net.split("/")[-1]
    if n.startswith(("UWB_", "A0_", "A1_", "A2_", "A3_", "TCXO", "CLK", "LTE", "GNSS", "SIM_")):
        return 2.0
    if n.startswith("+"):
        return 0.4
    return 1.0


def auto_place(fl, name, region=None, rots=(0, 90, 180, 270), extra_cost=None):
    """Greedy: weighted distance to placed pins of shared nets + LAMBDA * bbox growth."""
    parts = fl.parts
    c = fl.cl[name]
    placed_pins = {}
    for n in fl.placed:
        for ref, num, x, y, net in world_pads_of_cluster(fl.cl[n], parts):
            if net and net != "GND":
                placed_pins.setdefault(net, []).append((x, y))
    bb = fl.bbox()
    area0 = (bb[2] - bb[0]) * (bb[3] - bb[1])
    best = None
    rots = (c.fixed_rot,) if c.fixed_rot is not None else rots
    for R in rots:
        e = rot_rect(c.env, R)
        w, h = e[2] - e[0], e[3] - e[1]
        lp = world_pads_of_cluster(c, parts, 0, 0, R)
        nets = {}
        for ref, num, x, y, net in lp:
            if net in placed_pins:
                nets.setdefault(net, []).append((x, y))
        rx0, ry0, rx1, ry1 = region if region else (bb[0] - w - 3, bb[1] - h - 3, bb[2] + w + 3, bb[3] + h + 3)
        X0 = rx0 - e[0]
        X1 = rx1 - e[2]
        Y0 = ry0 - e[1]
        Y1 = ry1 - e[3]
        xs = [X0 + i * CGRID for i in range(int((X1 - X0) / CGRID) + 1)]
        ys = [Y0 + j * CGRID for j in range(int((Y1 - Y0) / CGRID) + 1)]
        for X in xs:
            for Y in ys:
                r = (e[0] + X, e[1] + Y, e[2] + X, e[3] + Y)
                nb = union([bb, r])
                cost = LAMBDA * ((nb[2] - nb[0]) * (nb[3] - nb[1]) - area0)
                for net, pts in nets.items():
                    wgt = net_weight(net)
                    if wgt == 0:
                        continue
                    tgt = placed_pins[net]
                    for (px, py) in pts[:3]:
                        cost += wgt * min(abs(px + X - qx) + abs(py + Y - qy) for qx, qy in tgt) / max(1, len(pts[:3]))
                if extra_cost:
                    cost += extra_cost(X, Y, R, r)
                if best is not None and cost >= best[0]:
                    continue
                if not fl.free_rects(r, c.world_rects(X, Y, R)):
                    continue
                best = (cost, X, Y, R)
    if best is None:
        raise RuntimeError("no room for cluster %s" % name)
    cost, X, Y, R = best
    c.X, c.Y, c.R = snap(X, CGRID), snap(Y, CGRID), R
    fl.placed.append(name)
    return cost


def floorplan(parts, clusters, W):
    """UWB 2 x 2 + clock band (explicit), then host/power packed into a region W mm wide east of it,
    the east-edge connectors pinned first so the power parts crowd around them."""
    fl = Floor(parts, clusters)
    G = CLUSTER_GAP
    # UWB 2 x 2: north row rot 180 (RF north), south row rot 0 (RF south).  Slots A1 NW, A3 NE, A0 SW, A2 SE:
    # going round the clock buffer the LMK1C1104 outputs reach the anchors in the cyclic order Y0/A0, Y2/A2,
    # Y3/A3, Y1/A1, and only a slot order with the same cyclic order lets the four clock lines run on F.Cu
    # without crossing (the old A0 SE / A2 SW slots forced one crossing).
    e1 = fl.put("U5", 180, x0=0.0, y0=0.0)
    e3 = fl.put("U7", 180, x0=e1[2] + G, y0=0.0)
    band_h = min(rot_rect(clusters["U31"].env, R)[3] - rot_rect(clusters["U31"].env, R)[1] for R in (0, 90)) + 2 * G + CGRID
    yb = max(e1[3], e3[3]) + band_h
    e0 = fl.put("U4", 0, x0=0.0, y0=yb)
    e2 = fl.put("U6", 0, x0=e0[2] + G, y0=yb)
    north_edge = min(clusters["U5"].Y + rot_pt(*clusters["U5"].members["J21"][:2], 180)[1],
                     clusters["U7"].Y + rot_pt(*clusters["U7"].members["J23"][:2], 180)[1])
    south_edge = clusters["U6"].Y + rot_pt(*clusters["U6"].members["J22"][:2], 0)[1]

    # clock buffer pose: equal buffer-output -> R -> C -> XTI paths.  The series R (22R) travels with U31 and the
    # DC-block C (2200 pF) sits at the XTI pin in the anchor cluster, so per anchor the path is
    #   Yk pin -> R near pad (moves) + R far pad -> C near pad (moves) + C far pad -> XTI (fixed by the anchor).
    # The netlist fixes which buffer output feeds which anchor, so only the buffer pose can be chosen.
    c31 = clusters["U31"]
    band = (0.0, max(e1[3], e3[3]) + G, max(e3[2], e0[2], e2[2]), yb - G)
    chains = []                      # (Y-pin net, R-C net, C near-pad xy, fixed C->XTI length)
    for n in range(4):
        u = "U%d" % (4 + n)
        wp = world_pads_of_cluster(clusters[u], parts)
        xti = [(x, y, net) for ref, num, x, y, net in wp if ref == u and num == "21"][0]
        cap = [(ref, num, x, y) for ref, num, x, y, net in wp if net == xti[2] and ref != u
               and ref.startswith("C") and parts[ref].value.lower().startswith("2200")]
        if not cap:
            raise RuntimeError("no XTI DC-block cap found for %s" % u)
        cref, cnum, cx, cy = cap[0]
        near = [(x, y, net) for ref, num, x, y, net in wp if ref == cref and num != cnum][0]
        chains.append((near[2], (near[0], near[1]), math.hypot(cx - xti[0], cy - xti[1])))

    def clock_paths(X, Y, R, segs=None):
        wp = world_pads_of_cluster(c31, parts, X, Y, R)
        out = []
        for rc_net, cxy, fixed in chains:
            rfar = [(ref, num, x, y) for ref, num, x, y, net in wp if net == rc_net]
            if not rfar:
                return None
            rref, rnum, rx, ry = rfar[0]
            rnear = [(x, y, net) for ref, num, x, y, net in wp if ref == rref and num != rnum][0]
            ypin = [(x, y) for ref, num, x, y, net in wp if ref == "U31" and net == rnear[2]]
            if not ypin:
                return None
            out.append(math.hypot(ypin[0][0] - rnear[0], ypin[0][1] - rnear[1])
                       + math.hypot(rx - cxy[0], ry - cxy[1]) + fixed)
            if segs is not None:
                segs.append(((ypin[0][0], ypin[0][1]), (rnear[0], rnear[1])))
                segs.append(((rx, ry), cxy))
        return out

    def crossings(segs):
        def ccw(a, b, c):
            return (c[1] - a[1]) * (b[0] - a[0]) - (b[1] - a[1]) * (c[0] - a[0])
        n = 0
        for i in range(0, len(segs), 2):          # each chain is two segments; compare different chains only
            for j in range(i + 2, len(segs), 2):
                for a, b in segs[i:i + 2]:
                    for c, e in segs[j:j + 2]:
                        if (ccw(a, b, c) * ccw(a, b, e) < 0) and (ccw(c, e, a) * ccw(c, e, b) < 0):
                            n += 1
        return n

    def clock_cost(X, Y, R, r):
        segs = []
        L = clock_paths(X, Y, R, segs)
        if L is None:
            return 1e6
        return 6.0 * (max(L) - min(L)) + 0.5 * sum(L) + 200.0 * crossings(segs)   # F.Cu only: no crossings

    auto_place(fl, "U31", region=band, extra_cost=clock_cost)
    segs = []
    L = clock_paths(c31.X, c31.Y, c31.R, segs)
    print("  clock paths A0..A3: %s mm (spread %.1f), %d crossings" % (" / ".join("%.1f" % v for v in L),
                                                                    max(L) - min(L), crossings(segs)), flush=True)
    for s in ("U10", "U11"):       # magnetometer / accelerometer: in the band if they fit, else beside the array
        if s in clusters:
            try:
                auto_place(fl, s, region=band)
            except RuntimeError:
                ub = fl.bbox()
                auto_place(fl, s, region=(ub[0] - 12, north_edge, ub[2] + 12, south_edge))

    x_host = max(e3[2], e0[2], e2[2]) + G
    x_east = x_host + W
    # mounting holes first: the four corners are reserved before the edge connectors and the packer take them
    bx0, bx1 = 0.0, x_east
    inside_only = True

    def corner_place(name, corner, reg):
        cost = lambda X, Y, R, r, cx=corner[0], cy=corner[1]: 50 * math.hypot((r[0] + r[2]) / 2 - cx, (r[1] + r[3]) / 2 - cy)
        auto_place(fl, name, region=reg, extra_cost=cost, rots=(0,))

    # each hole searches a window at its own corner, before the packer fills the corners
    win = 14.0
    for h, (cx, cy) in (("H1", (bx0, north_edge)), ("H2", (bx0, south_edge)), ("H3", (bx1, north_edge)), ("H4", (bx1, south_edge))):
        if h in clusters:
            out = 0.0 if inside_only else 10.0
            wx0, wx1 = (cx - out, cx + win) if cx == bx0 else (cx - win, cx + out)
            wy0, wy1 = (cy, cy + win) if cy == north_edge else (cy - win, cy)
            try:
                corner_place(h, (cx, cy), (wx0, wy0, wx1, wy1))
            except RuntimeError:          # corner taken by a fixed part: allow 10 mm outward
                inside_only = False
                wx0, wx1 = (cx - 10.0, cx + win) if cx == bx0 else (cx - win, cx + 10.0)
                corner_place(h, (cx, cy), (wx0, wy0, wx1, wy1))
            inside_only = True
    # east-edge connectors first: mating face on the east edge (rot 90 turns the +Y opening east)
    for ref, rot in (("J2", 90), ("J1", 90), ("J501", 90), ("J500", 0)):
        if ref not in clusters:
            continue
        c = clusters[ref]
        c.fixed_rot = rot
        e = rot_rect(c.env, rot)
        auto_place(fl, ref, region=(x_east - (e[2] - e[0]) - 0.01, north_edge, x_east + 0.01, south_edge))
    # host: BT840 antenna on the north edge (keep-out from -8.4 to -1.3 in module y at rot 0)
    clusters["U3"].fixed_rot = 0
    fl.put("U3", 0, x0=x_host, Y=north_edge + 8.4)
    clusters["U20"].fixed_rot = 0   # UWB pins west, LTE east, SIM south, UART north
    region = (x_host, north_edge, x_east, south_edge)
    auto_place(fl, "U20", region=(x_host, north_edge, min(x_east, x_host + 40), south_edge))

    # host RF front ends straight after the modem, before the big clusters take the space around it:
    # GNSS LNA (output link R123 -> R125 at pin 42), GNSS u.FL (-> C123 at the LNA input), LTE u.FL (pi -> pin 35).
    def rf_pull(name, rf_nets, wgt=10.0):
        placed_pts = {}
        for n in fl.placed:
            for ref, num, x, y, net in world_pads_of_cluster(fl.cl[n], parts):
                if net in rf_nets:
                    placed_pts.setdefault(net, []).append((x, y))

        def cost(X, Y, R, r):
            c = 0.0
            for ref, num, x, y, net in world_pads_of_cluster(fl.cl[name], parts, X, Y, R):
                if net in placed_pts:
                    c += wgt * min(math.hypot(x - qx, y - qy) for qx, qy in placed_pts[net])
            return c
        return cost

    for name, rf_nets in (("U24", {"/Connectivity/GNSS_RF_A"}),
                          ("J11", {"/Connectivity/GNSS_ANT"}),
                          ("J10", {"/Connectivity/LTE_RF_PIN"})):
        if name in clusters and name not in fl.placed:
            auto_place(fl, name, region=region, extra_cost=rf_pull(name, rf_nets))
    rest = [n for n in clusters if n not in fl.placed and not n.startswith(("H", "FID"))]

    def conn_score(n):
        mine = {p[5] for r in clusters[n].all_local() for p in parts[r].pads if p[5] and p[5] != "GND"}
        have = set()
        for m in fl.placed:
            have |= {p[5] for r in clusters[m].all_local() for p in parts[r].pads if p[5]}
        area = (clusters[n].env[2] - clusters[n].env[0]) * (clusters[n].env[3] - clusters[n].env[1])
        return (-round(area / 40.0), -len(mine & have))     # big clusters first, then most connected

    # switching hot loops (3V3 buck U8+L1, LTE buck-boost U40+L300, charger U1+L500) stay >= GNSS_KEEP from the
    # GNSS front end (LNA U24 and its u.FL J11): GNSS works at about -130 dBm and the LNA input is the weak point
    gnss = [fl.cl[n].world_env() for n in ("U24", "J11") if n in fl.placed]

    def gnss_keep(X, Y, R, r):
        for g in gnss:
            dx = max(g[0] - r[2], r[0] - g[2], 0.0)
            dy = max(g[1] - r[3], r[1] - g[3], 0.0)
            if math.hypot(dx, dy) < GNSS_KEEP:
                return 1e5
        return 0.0

    while rest:
        rest.sort(key=conn_score)
        n = rest.pop(0)
        auto_place(fl, n, region=region, extra_cost=gnss_keep if n in ("U8", "U40", "U1") else None)

    bb = fl.bbox()
    for f, corner in (("FID1", (bb[0], north_edge)), ("FID2", (bb[2], north_edge)), ("FID3", (bb[0], south_edge))):
        if f in clusters:
            corner_place(f, corner, (bb[0], north_edge, bb[2], south_edge))
    return fl, north_edge, south_edge, x_east


def apply_board(board, parts, log):
    """Write poses to the footprints, clear stale copper/outline, redraw the keep-out rule areas."""
    ox, oy = 50.0, 50.0       # sheet offset of the layout origin
    for r, p in parts.items():
        fp = p.fp
        if p.x is None:
            log.append("UNPLACED %s" % r)
            continue
        if p.side == "B" and not fp.IsFlipped():
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)   # as place_testpads_bottom.py
        fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(p.x + ox), pcbnew.FromMM(p.y + oy)))
        fp.SetOrientationDegrees(p.rot)
    # zones and tracks first, drawings last: touching Zones() after Remove() of a drawing segfaults
    # KiCad 10.0.5's bindings (see place_bay_station.py)
    zones = list(board.Zones())
    drawings = list(board.GetDrawings())
    tracks = list(board.GetTracks())      # also before any Remove(): GetTracks() breaks after a zone removal
    for z in zones:
        board.Remove(z)
    for t in tracks:
        board.Remove(t)
    for d in drawings:
        if d.GetLayer() == pcbnew.Edge_Cuts:
            board.Remove(d)

    def keepout(name, rect, layers, vias=True):
        z = pcbnew.ZONE(board)
        z.SetIsRuleArea(True)
        z.SetZoneName(name)
        ls = pcbnew.LSET()
        for l in layers:
            ls.AddLayer(l)
        z.SetLayerSet(ls)
        z.SetDoNotAllowTracks(True)
        z.SetDoNotAllowVias(vias)
        z.SetDoNotAllowZoneFills(True)
        z.SetDoNotAllowPads(False)
        z.SetDoNotAllowFootprints(False)
        # build the outline in the zone's own polygon: SetOutline() adopts a Python-owned SHAPE_POLY_SET, which
        # Python then frees when this function returns -> Save() segfaults (KiCad 10.0.5)
        ps = z.Outline()
        ps.RemoveAllContours()
        ps.NewOutline()
        x0, y0, x1, y1 = rect
        for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
            ps.Append(pcbnew.FromMM(x + ox), pcbnew.FromMM(y + oy))
        board.Add(z)
        z.thisown = 0             # the board owns the zone too

    allcu = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu]
    u3p = parts["U3"]
    keepout("KO_BT840_antenna", rot_rect((-7.5, -8.4, 7.5, -1.3), u3p.rot, u3p.x, u3p.y), allcu)
    for n in range(4):
        u = parts["U%d" % (4 + n)]
        keepout("KO_DW3210_A%d_body" % n, (u.x - 2.0, u.y - 2.0, u.x + 2.0, u.y + 2.0), [pcbnew.F_Cu, pcbnew.In1_Cu])



# ---------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dump")
    ap.add_argument("--no-save", action="store_true")
    ap.add_argument("--pcb", default=PCB)
    ap.add_argument("--from-json", help="apply the poses of an earlier --dump instead of searching")
    ap.add_argument("--w", type=float, help="use exactly this host/power region width (no search)")
    ap.add_argument("--w0", type=float, default=62.0, help="first host/power region width tried (mm)")
    args = ap.parse_args()
    pcbnew.KIID.SeedGenerator(20261223)
    board = pcbnew.LoadBoard(args.pcb)
    parts = {}
    for fp in board.GetFootprints():
        p = Part(fp)
        parts[p.ref] = p
    sats = json.load(open(SATS))
    for s in list(sats):
        if s not in parts:
            del sats[s]
    log = []
    tps = sorted(r for r in parts if r.startswith("TP"))
    sat_refs = set(sats)
    anchors = [r for r in parts if r not in sat_refs and r not in tps]
    for r in anchors:
        parts[r].ring = ring_for(parts[r])

    if args.from_json:
        d = json.load(open(args.from_json))
        missing = sorted(set(parts) - set(d["parts"]))
        if missing:
            raise SystemExit("dump lacks %s" % missing)
        for r, q in d["parts"].items():
            parts[r].x, parts[r].y, parts[r].rot, parts[r].side = q["x"], q["y"], q["rot"], q["side"]
        apply_board(board, parts, log)
        for l in log:
            print(l)
        print("applied %d poses from %s" % (len(d["parts"]), args.from_json))
        if not args.no_save:
            save_board(board, args.pcb)
            print("saved", args.pcb)
        return

    # ---- clusters
    clusters = {}
    slaved = set()
    for n in range(4):
        u = "U%d" % (4 + n)
        mem, rfs = rf_template(n, parts[u].ring[3])
        members = {u: (0.0, 0.0, 0)}
        members.update(mem)
        c = Cluster(u, members)
        c.sats.update({k: v for k, v in rfs.items() if k in parts})
        clusters[u] = c
        slaved |= set(mem)
    # anchors that travel with another anchor (hot loops); pose found by seat()
    hot = {"U8": ["L1"], "U40": ["L300"], "U1": ["L500"], "U31": ["U30"]}
    for main_ref, subs in hot.items():
        c = Cluster(main_ref, {main_ref: (0.0, 0.0, 0)})
        for s in subs:
            shared = [p for p in parts[main_ref].pads if p[5] and p[5] in parts[s].nets() and p[5] != "GND"]
            if not shared and s == "U30":    # TCXO_OUT reaches U31 through R230: aim at CLKIN pin 1
                shared = [parts[main_ref].pad("1")]
            tx = sum(p[1] for p in shared) / len(shared)
            ty = sum(p[2] for p in shared) / len(shared)
            obs = local_obstacles(c, parts)
            obs_r = [(k, r, grow(o, parts[s].ring[2] - parts[s].cy[2]) if k == "ring" else o) for k, r, o in obs]
            best = None
            for R in (0, 90, 180, 270):
                for i in range(-40, 41):
                    for j in range(-40, 41):
                        x, y = snap(tx + i * GRID), snap(ty + j * GRID)
                        rr = rot_rect(parts[s].ring, R, x, y)
                        if any(overlap(rr, o) for k, _, o in obs_r):
                            continue
                        d = min(math.hypot(x + rot_pt(p[1], p[2], R)[0] - tx, y + rot_pt(p[1], p[2], R)[1] - ty)
                                for p in parts[s].pads if p[5] in {q[5] for q in shared} or s == "U30")
                        if best is None or d < best[0]:
                            best = (d, x, y, R)
            c.members[s] = best[1:]
            slaved.add(s)
        clusters[main_ref] = c
    for r in anchors:
        if r in slaved or r in clusters:
            continue
        clusters[r] = Cluster(r, {r: (0.0, 0.0, 0)})
    free_sats = {s for s, v in sats.items() if v["owner"] == "FREE"}
    for name, c in clusters.items():
        solve_cluster(c, parts, {s: v for s, v in sats.items() if s not in free_sats}, log)

    # ---- floorplan: narrowest host/power region that packs
    def try_w(W):
        for c in clusters.values():
            c.X = c.Y = None
            c.R = 0
            if c.name in ("J2", "J1", "J501", "J500", "U3", "U20"):
                c.fixed_rot = None
        try:
            r = floorplan(parts, clusters, W)
            print("floorplan: W = %.0f fits" % W, flush=True)
            return r
        except RuntimeError as e:
            print("floorplan: W = %.0f does not fit (%s)" % (W, e), flush=True)
            return None

    # coarse 6 mm steps, then back off in 2 mm steps (each trial is about a minute)
    if args.w:
        res = try_w(args.w)
        if res is None:
            raise SystemExit("W = %.0f does not fit" % args.w)
        W = None
    else:
        res, W = None, args.w0
    while W is not None and res is None and W < 160:
        res, W = try_w(W), W + 6
    if res is None:
        raise SystemExit("no floorplan")
    if W is not None:
        W -= 6
        for Wf in (W - 4, W - 2):
            r2 = try_w(Wf)
            if r2 is not None:
                res = r2
                break
        else:
            res = try_w(W)                  # re-run the winner: clusters hold the last trial's poses
    fl, north_edge, south_edge, x_east = res

    # ---- world poses
    for name, c in clusters.items():
        for ref, (x, y, r) in c.all_local().items():
            wx, wy = rot_pt(x, y, c.R)
            p = parts[ref]
            p.x, p.y, p.rot = c.X + wx, c.Y + wy, (r + c.R) % 360

    # free satellites (C72-C74: array +3V3 entry bank)
    occupied = []
    for ref, p in parts.items():
        if p.x is not None:
            occupied.append(("sat" if ref in sat_refs else "ring", ref,
                             grow(p.wrect(), PP_GAP / 2) if ref in sat_refs else p.wring()))
    for s in sorted(free_sats):
        near = [parts[n] for n in sats[s].get("near", []) if parts[n].x is not None]
        tx = sum(p.x for p in near) / len(near)
        ty = sum(p.y for p in near) / len(near)
        res = seat(parts[s], (tx, ty), "", occupied, radius=14.0)
        x, y, r, _ = res
        parts[s].x, parts[s].y, parts[s].rot = x, y, r
        occupied.append(("sat", s, grow(parts[s].wrect(), PP_GAP / 2)))

    # ---- test pads on B.Cu
    bb = union([p.wrect() for r, p in parts.items() if p.x is not None and not r.startswith(("H", "FID"))
                and not re.match(r"J2[0-3]$", r)])
    bb = (bb[0], north_edge, bb[2], south_edge)
    no_tp = []
    for r, p in parts.items():
        if p.x is None:
            continue
        if p.ring_kind in ("fine", "module") or r == "U30" or re.match(r"(J2[0-7]|C47|C55|C63|C71|R22[0-3])$", r):
            no_tp.append(p.wring())
        if p.tht and p.side == "F":        # through-hole pins and holes come out on the bottom
            no_tp.append(grow(p.wrect(), 0.5))
    tp_pts = []
    netpins = {}
    for r, p in parts.items():
        if p.x is None or r.startswith("TP"):
            continue
        for num, x, y, net in p.wpads():
            if net:
                netpins.setdefault(net, []).append((x, y))
    for t in tps:
        p = parts[t]
        net = next(iter(p.nets()), "")
        pts = netpins.get(net, [((bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2)])
        tx = sum(q[0] for q in pts) / len(pts)
        ty = sum(q[1] for q in pts) / len(pts)
        best = None
        for i in range(-120, 121):
            for j in range(-120, 121):
                x, y = snap(tx + i * 0.5, 0.5), snap(ty + j * 0.5, 0.5)
                c = min(math.hypot(x - qx, y - qy) for qx, qy in pts)
                if best is not None and c >= best[0]:
                    continue
                r = rot_rect(p.cy, 0, x, y)
                if not (bb[0] + 1 <= r[0] and r[2] <= bb[2] - 1 and bb[1] + 1 <= r[1] and r[3] <= bb[3] - 1):
                    continue
                if any(overlap(r, o) for o in no_tp):
                    continue
                if any(math.hypot(x - a, y - b) < TP_PITCH for a, b in tp_pts):
                    continue
                best = (c, x, y)
        if best is None:
            log.append("FAIL test pad %s" % t)
            continue
        p.x, p.y, p.rot, p.side = best[1], best[2], 0, "B"
        tp_pts.append((best[1], best[2]))

    # ---- checks
    world = [(r, p) for r, p in parts.items() if p.x is not None and p.side == "F"]
    clashes = []
    for i in range(len(world)):
        ri, pi = world[i]
        a = pi.wrect()
        for j in range(i + 1, len(world)):
            rj, pj = world[j]
            if overlap(a, pj.wrect()):
                clashes.append((ri, rj))
    tht = [(r, grow(p.wrect(), 0.5)) for r, p in parts.items() if p.x is not None and p.side == "F" and p.tht]
    for r, p in parts.items():
        if p.x is not None and p.side == "B":
            for r2, q in tht:
                if overlap(p.wrect(), q):
                    clashes.append((r, r2))
    ring_hits = []
    for r, p in world:
        if r in sat_refs:
            for r2, p2 in world:
                if r2 in sat_refs or r2 == r:
                    continue
                if overlap(p.wrect(), p2.wring()):
                    ring_hits.append((r, r2))

    apply_board(board, parts, log)

    # ---- report
    top = [p for r, p in parts.items() if p.x is not None and p.side == "F" and not re.match(r"J2[0-3]$", r)]
    ext = union([p.wrect() for p in top])
    ext = (ext[0], north_edge, ext[2], south_edge)
    print("placed %d parts (%d test pads on B.Cu)" % (sum(1 for p in parts.values() if p.x is not None), len(tp_pts)))
    print("extent (SMA edges as north/south): %.1f x %.1f mm = %.0f mm^2" % (ext[2] - ext[0], ext[3] - ext[1],
                                                                             (ext[2] - ext[0]) * (ext[3] - ext[1])))
    print("courtyard clashes: %d   satellites inside a ring: %d" % (len(clashes), len(ring_hits)))
    for c in clashes[:20]:
        print("  clash", c)
    for c in ring_hits[:20]:
        print("  ring", c)
    # magnetometer keep-away (orientation_notes: U10 >= 25 mm from switcher inductors, >= 20 mm from LTE PA supply)
    def ctr_dist(a, b):
        return math.hypot(a.x - b.x, a.y - b.y)
    for mag in ("U10",):
        if mag not in parts or parts[mag].x is None:
            continue
        m = parts[mag]
        for L in ("L1", "L300", "L500"):
            if L in parts and parts[L].x is not None:
                d = ctr_dist(m, parts[L])
                print("  %s-%s %.1f mm %s" % (mag, L, d, "ok" if d >= 25 else "TOO CLOSE (<25)"))
        vb = [(ctr_dist(m, p), r) for r, p in parts.items() if p.x is not None and r != mag
              and any(net == "+VBAT_LTE" for _, _, _, net in p.wpads())]
        for h in ("H1", "H2", "H3", "H4"):
            if h in parts and parts[h].x is not None:
                d = ctr_dist(m, parts[h])
                print("  %s-%s %.1f mm %s" % (mag, h, d, "ok" if d >= 30 else "TOO CLOSE (<30, steel screw)"))
        if vb:
            d, r = min(vb)
            print("  %s nearest +VBAT_LTE part %s %.1f mm %s" % (mag, r, d, "ok" if d >= 20 else "TOO CLOSE (<20)"))
    for l in log:
        print(l)
    if args.dump:
        d = {"ext": ext, "north": north_edge, "south": south_edge, "parts": {}, "clusters": {}}
        for r, p in parts.items():
            if p.x is None:
                continue
            d["parts"][r] = {"x": p.x, "y": p.y, "rot": p.rot, "side": p.side, "rect": p.wrect(),
                             "ring": p.wring() if r not in sat_refs and not r.startswith("TP") else None,
                             "kind": p.ring_kind, "sat": r in sat_refs, "value": p.value,
                             "pads": [(n, x, y, net) for n, x, y, net in p.wpads()], "dnp": p.dnp}
        for n, c in clusters.items():
            if c.X is not None:
                d["clusters"][n] = c.world_env()
        json.dump(d, open(args.dump, "w"))
    if not args.no_save:
        save_board(board, args.pcb)
        print("saved", args.pcb)


if __name__ == "__main__":
    main()
