#!/usr/bin/env python3
"""Set the bay-station board to its 6-copper-layer stackup.  KiCad's python.  Idempotent: a second
run writes byte-identical output.

    kicad-python apply_stackup.py --board SCRATCH.kicad_pcb [--out X]

What it does (source of truth: stackup.py STACK for thicknesses/Dk, hs_nets.json "stackup" for the
layer roles; rationale: docs/routing-plan.md section 1):
  1. BOARD.SetCopperLayerCount(6): F.Cu, In1.Cu .. In4.Cu, B.Cu.
  2. KiCad layer types: In1.Cu and In4.Cu are the GND planes -> type "power" (exporters such as the
     Specctra DSN used by an external router then treat them as non-routing), the rest "signal".
  3. Rule areas that were drawn for the 4-layer board and must cover every copper layer
     (hs_nets.json stackup.ko_all_copper, i.e. KO_BT840_antenna) get In3.Cu/In4.Cu added.
  4. The (setup (stackup ...)) block and (general (thickness ...)) are rewritten as TEXT: pcbnew's
     python binding does not expose BOARD_STACKUP (the in-memory descriptor stays the old 4-layer one
     after SetCopperLayerCount), so the block is generated from stackup.STACK and spliced in.
  5. The Cmts.User stackup note (a gr_text drawn by an earlier run) is regenerated.
Through vias only: nothing here creates a blind/buried/micro via, and pcbutil.add_via is F.Cu..B.Cu.

Never touches the .kicad_pro (pcbutil.save_board restores it) and never fills a zone.
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew
import pcbutil as U
import stackup as SK

NOTE_KEY = "BAY STATION -- "


def note_text(spec):
    st = spec["stackup"]
    lines = ["BAY STATION -- %d-LAYER CONTROLLED-IMPEDANCE STACKUP (scripts/layout/stackup.py, apply_stackup.py)" % st["copper_layers"],
             "Build: JLCPCB-listed JLC06161H-7628 (jlcpcb.com/impedance, read 2026-11-23 via a summarising fetch: UNVERIFIED).",
             "  " + " / ".join("%s %.4g um" % (n.replace("dielectric ", "dielectric-"), t * 1000) for (n, k, t, m, e, d) in SK.STACK)
             + "  =  %.3f mm" % SK.TOTAL_MM,
             "  prepreg (7628) Dk 4.4, core Dk 4.6 (fab page; tan d 0.02 is KiCad's default, NOT a fab value).",
             "Roles: F.Cu signal H | In1 GND plane (RF reference, h=%.4f mm) | In2 signal V + GND island under each DW3210" % SK.H_F_IN1,
             "  | In3 signal H + power pours | In4 GND plane | B.Cu signal V.  Through vias only.",
             "DW3000 Datasheet v1.1 s7.3 / Fig 35: copper cleared under each DW3210 on F.Cu and In1.Cu; the first solid ground is the",
             "  In2.Cu island, %.4f mm below F.Cu (Qorvo: >= 0.45 mm); no vias under the body.  RF1/RF2/CLK are %.2f mm microstrip over In1."
             % (SK.H_F_IN2, spec["stackup"]["rf50_width_mm"]),
             "The fab's own stackup and impedance report govern: re-run stackup.py with their numbers (docs/routing-plan.md s9)."]
    return "\n".join(lines)


def stackup_block(indent="\t\t"):
    """The (stackup ...) s-expression for stackup.STACK, in KiCad's own layout."""
    t1, t2 = indent + "\t", indent + "\t\t"
    out = [indent + "(stackup"]

    def layer(name, typ, thick=None, extra=()):
        out.append('%s(layer "%s"' % (t1, name))
        out.append('%s(type "%s")' % (t2, typ))
        if thick is not None:
            out.append("%s(thickness %s)" % (t2, ("%.4f" % thick).rstrip("0").rstrip(".")))
        for e in extra:
            out.append(t2 + e)
        out.append(t1 + ")")

    layer("F.SilkS", "Top Silk Screen")
    layer("F.Paste", "Top Solder Paste")
    mask = ['(material "Solder Resist")', "(epsilon_r %s)" % SK.ER_MASK, "(loss_tangent %s)" % SK.TAND_MASK]
    layer("F.Mask", "Top Solder Mask", SK.MASK_MM, mask)
    for (name, kind, t, mat, er, td) in SK.STACK:
        if kind == "copper":
            layer(name, "copper", t)
        else:
            layer(name, kind, t, ['(material "%s")' % mat, "(epsilon_r %s)" % er, "(loss_tangent %s)" % td])
    layer("B.Mask", "Bottom Solder Mask", SK.MASK_MM, mask)
    layer("B.Paste", "Bottom Solder Paste")
    layer("B.SilkS", "Bottom Silk Screen")
    out.append('%s(copper_finish "None")' % t1)
    out.append("%s(dielectric_constraints no)" % t1)
    out.append(indent + ")")
    return "\n".join(out) + "\n"


def _span(text, start):
    """index just past the s-expression that opens at text[start] == '(' (strings respected)."""
    depth, i, n = 0, start, len(text)
    while i < n:
        c = text[i]
        if c == '"':
            i += 1
            while text[i] != '"':
                i += 2 if text[i] == "\\" else 1
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    raise ValueError("unbalanced s-expression")


def patch_text(path):
    """Splice the generated (stackup) block and the total thickness into the saved .kicad_pcb."""
    text = open(path, encoding="utf-8").read()
    a = text.index("\t\t(stackup")
    b = _span(text, a + 2)
    if text[b] == "\n":
        b += 1
    text = text[:a] + stackup_block() + text[b:]
    text, n = re.subn(r"(\(general\s*\n\s*\(thickness )[0-9.]+(\))", lambda m: "%s%s%s" % (m.group(1), SK.TOTAL_MM, m.group(2)), text, count=1)
    if n != 1:
        raise SystemExit("could not set (general (thickness))")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def apply(board, spec):
    """In-memory part (layer count, types, rule-area layer sets, note).  Returns a report dict."""
    st = spec["stackup"]
    rep = {}
    board.SetCopperLayerCount(st["copper_layers"])
    for name, typ in st["kicad_layer_type"].items():
        board.SetLayerType(U.LAYER_ID[name], {"signal": pcbnew.LT_SIGNAL, "power": pcbnew.LT_POWER}[typ])
    allcu = U.layer_ids(st["layers"])
    fixed = []
    for z in board.Zones():
        if str(z.GetZoneName()) in st.get("ko_all_copper", []):
            ls = z.GetLayerSet()
            for l in allcu:
                ls.AddLayer(l)
            z.SetLayerSet(ls)
            fixed.append(str(z.GetZoneName()))
    rep["ko_all_copper"] = fixed
    notes = 0
    for d in board.GetDrawings():
        if d.GetClass() == "PCB_TEXT" and str(d.GetText()).startswith(NOTE_KEY):
            d.SetText(note_text(spec))
            notes += 1
    rep["notes"] = notes
    return rep


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--board", required=True)
    ap.add_argument("--out")
    a = ap.parse_args()
    pcbnew.KIID.SeedGenerator(0x57175)
    spec = U.load_spec()
    b = U.load_board(a.board)
    rep = apply(b, spec)
    out = a.out or a.board
    U.save_board(b, out)
    patch_text(out)
    print("6-layer stackup applied:", rep, "| total %.4f mm" % SK.TOTAL_MM)


if __name__ == "__main__":
    main()
