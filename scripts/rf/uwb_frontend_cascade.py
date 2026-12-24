#!/usr/bin/env python3
"""Cascaded S-parameter model of one bay-station UWB anchor RF chain, DW3210 RF1 pin to SMA.

    python3 scripts/rf/uwb_frontend_cascade.py --out <scratch dir> [--draws 300] [--len pa_lna=2.0 ...]

Run it from a scratch directory or pass --out; it writes PNG plots and a JSON summary there,
never into the repo. Needs scikit-rf, numpy, matplotlib (scripts/rf/requirements.txt).

Chain (bay-station/uwb_frontend_notes.md):
    DW3210 RF1 - line - C47 2.0pF - C200 DNP pad - R220 0R - line - QM14070 (RFIN->RFOUT) - line
    - QM14068 (OUT<-IN, i.e. flipped) - line - J24 MS-156C3 - line - D20 TVS - line - SMA + launch

States: TX (PA mode, LNA bypass, DW -> antenna), RX (PA bypass, LNA high gain, antenna -> DW),
BYPASS (both parts in bypass, DW -> antenna).

**Most blocks are PLACEHOLDERS** built from datasheet magnitudes (gain, return loss) with UNKNOWN
reflection phases. The script draws those phases at random (Monte Carlo) and reports the spread,
so the numbers are an envelope, not a prediction. Every block reports whether it came from a real
Touchstone file in scripts/rf/models/ or from a placeholder; see scripts/rf/models/README.md for the
file names and port conventions. Drop the vendor files in and re-run; nothing else changes.

What it is for: gain ripple and group-delay ripple across CH5 (6489.6 MHz +/- 249.6 MHz), and how they
grow with the PA-LNA track length (--sweep, --sweep-key). Group delay matters here because 1 cm of path = 33 ps.
What it is NOT: absolute group delay (placeholder devices carry no internal delay), noise figure,
compression, or anchor-to-anchor delay spread.
"""
import argparse
import json
import pathlib

import numpy as np
import skrf as rf
from skrf.media import MLine, DefinedGammaZ0

HERE = pathlib.Path(__file__).resolve().parent
MODELS = HERE / 'models'

F_CENTER = 6489.6e6
CH5 = (F_CENTER - 249.6e6, F_CENTER + 249.6e6)          # 499.2 MHz channel bandwidth

# Stackup: JLC06161H-7628, F.Cu 35 um over 210.4 um 7628 prepreg, Dk 4.4, In1 GND (docs/decisions.md).
# RF50 track 0.35 mm (bay-station.kicad_pro). Loss tangent is NOT given in the repo: 0.02 is a PLACEHOLDER.
STACKUP = dict(w=0.35e-3, h=210.4e-6, t=35e-6, ep_r=4.4, tand=0.02)

# Track lengths in mm, pad centre to pad centre. PLACEHOLDERS until the front ends are placed
# (the 2026-12-24 placement had 16.12 mm pin-to-SMA before the front end was inserted).
LENGTHS = dict(dw_c47=0.8, c47_r220=1.0, r220_pa=1.5, pa_lna=1.0, lna_sw=1.5, sw_tvs=1.5, tvs_sma=1.5)

# Datasheet magnitudes for the placeholder device models (dB). Reverse isolation of the active modes
# is not given in either datasheet: -25 dB is a PLACEHOLDER.
DEVICES = {
    # QM14070 DS Rev G, CH5: Tx_1/Tx_2 gain, Tx_8.x / Tx_9.x return loss. Port 1 = RFIN, port 2 = RFOUT.
    ('QM14070', 'pa'):     dict(s21=14.2, rl1=11.0, rl2=8.0, s12=-25.0),
    ('QM14070', 'bypass'): dict(s21=-0.84, rl1=33.0, rl2=24.0, s12=-0.84),
    # QM14068 DS Rev L s8, 6.2-6.8 GHz. Port 1 = LNA IN (pin 2), port 2 = LNA OUT (pin 6).
    ('QM14068', 'hg'):     dict(s21=15.0, rl1=12.3, rl2=8.5, s12=-25.0),
    ('QM14068', 'bypass'): dict(s21=-0.86, rl1=18.2, rl2=19.7, s12=-0.86),
    # Hirose MS-156C3 unmated, 6-11 GHz: IL 0.4 dB max, VSWR 1.5 max (RL 14.0 dB). Port 1 = C, port 2 = A.
    ('MS156C3', 'thru'):   dict(s21=-0.4, rl1=14.0, rl2=14.0, s12=-0.4),
}
# Terminations (return loss, dB), phase unknown -> drawn at random. All PLACEHOLDERS.
TERMINATIONS = dict(dw_pin=10.0,     # DW3210 RF1 port: DS gives 50 ohm, no return-loss figure
                    antenna=9.5,     # antenna + coax, VSWR 2:1 assumed
                    sma_launch=15.0)  # SMA launch: centre pad 1.52 mm vs 0.35 mm track, not yet EM-simulated

STATES = {'TX': dict(pa='pa', lna='bypass', direction='fwd'),
          'RX': dict(pa='bypass', lna='hg', direction='rev'),
          'BYPASS': dict(pa='bypass', lna='bypass', direction='fwd')}


def db2mag(db):
    return 10 ** (db / 20.0)


class Chain:
    def __init__(self, freq, lengths, rng):
        self.f = freq
        self.lengths = lengths
        self.rng = rng
        self.ideal = DefinedGammaZ0(frequency=freq, z0=50)
        self.ml = MLine(frequency=freq, z0_port=50, **STACKUP)
        self.sources = {}

    # ---- blocks -------------------------------------------------------------------------------
    def touchstone(self, name):
        p = MODELS / f'{name}.s2p'
        if not p.exists():
            return None
        n = rf.Network(str(p))
        if n.f[0] > self.f.f[0] or n.f[-1] < self.f.f[-1]:
            raise SystemExit(f'{p}: covers {n.f[0]/1e9:.2f}-{n.f[-1]/1e9:.2f} GHz, need '
                             f'{self.f.f[0]/1e9:.2f}-{self.f.f[-1]/1e9:.2f} GHz')
        return n.interpolate(self.f)

    def device(self, part, mode, phases):
        name = f'{part}_{mode}'
        n = self.touchstone(name)
        if n is not None:
            self.sources[name] = f'models/{name}.s2p'
            return n
        d = DEVICES[(part, mode)]
        self.sources[name] = 'PLACEHOLDER (datasheet magnitudes, random reflection phase)'
        s = np.zeros((len(self.f), 2, 2), complex)
        s[:, 0, 0] = db2mag(-d['rl1']) * np.exp(1j * phases[f'{name}.s11'])
        s[:, 1, 1] = db2mag(-d['rl2']) * np.exp(1j * phases[f'{name}.s22'])
        s[:, 1, 0] = db2mag(d['s21'])
        s[:, 0, 1] = db2mag(d['s12'])
        return rf.Network(frequency=self.f, s=s, z0=50, name=name)

    def lumped(self, name, net, note):
        n = self.touchstone(name)
        if n is not None:
            self.sources[name] = f'models/{name}.s2p'
            return n
        self.sources[name] = f'PLACEHOLDER ({note})'
        return net

    def line(self, key):
        return self.ml.line(self.lengths[key] * 1e-3, unit='m', name=key)

    def sma(self, phases):
        n = self.touchstone('SMA_launch')
        if n is not None:
            self.sources['SMA_launch'] = 'models/SMA_launch.s2p'
            return n
        self.sources['SMA_launch'] = ('PLACEHOLDER (CONSMA020.062-G IL 0.23 dB per DS21264 Table 3; '
                                      f'launch RL {TERMINATIONS["sma_launch"]} dB assumed, random phase)')
        s = np.zeros((len(self.f), 2, 2), complex)
        g = db2mag(-TERMINATIONS['sma_launch'])
        s[:, 0, 0] = g * np.exp(1j * phases['sma.s11'])
        s[:, 1, 1] = g * np.exp(1j * phases['sma.s22'])
        s[:, 1, 0] = s[:, 0, 1] = db2mag(-0.23) * np.sqrt(1 - g ** 2)
        return rf.Network(frequency=self.f, s=s, z0=50, name='SMA_launch')

    def build(self, pa_mode, lna_mode, phases):
        i = self.ideal
        c47 = self.lumped('C47', i.inductor(0.35e-9) ** i.capacitor(2.0e-12) ** i.resistor(0.2),
                          '2.0 pF + 0.35 nH ESL + 0.2 ohm ESR; Murata GRM1555C1H2R0BA01D S2P not loaded')
        c200 = self.lumped('C200_pad', i.shunt_capacitor(0.03e-12), 'empty 0402 pad, 0.03 pF')
        r220 = self.lumped('R220', i.inductor(0.3e-9), '0R 0402 as 0.3 nH')
        tvs = self.lumped('D20', i.shunt_capacitor(0.15e-12), 'TPD1E0B04 CL 0.15 pF typ (TI SLVSDG9C), no package L')
        pa = self.device('QM14070', pa_mode, phases)
        lna = self.device('QM14068', lna_mode, phases).flipped()     # OUT faces the PA, IN faces the antenna
        sw = self.device('MS156C3', 'thru', phases)                 # port 1 = C (chip side), port 2 = A
        return (self.line('dw_c47') ** c47 ** self.line('c47_r220') ** c200 ** r220 ** self.line('r220_pa')
                ** pa ** self.line('pa_lna') ** lna ** self.line('lna_sw') ** sw ** self.line('sw_tvs')
                ** tvs ** self.line('tvs_sma') ** self.sma(phases))

    # ---- evaluation ---------------------------------------------------------------------------
    def draw_phases(self, zero=False):
        keys = [f'{p}_{m}.{s}' for (p, m) in DEVICES for s in ('s11', 's22')] + ['sma.s11', 'sma.s22', 'dw', 'ant']
        return {k: (0.0 if zero else self.rng.uniform(0, 2 * np.pi)) for k in keys}

    def evaluate(self, state, phases):
        st = STATES[state]
        net = self.build(st['pa'], st['lna'], phases)
        g_dw = db2mag(-TERMINATIONS['dw_pin']) * np.exp(1j * phases['dw'])
        g_ant = db2mag(-TERMINATIONS['antenna']) * np.exp(1j * phases['ant'])
        if st['direction'] == 'rev':
            net, gs, gl = net.flipped(), g_ant, g_dw
        else:
            gs, gl = g_dw, g_ant
        s11, s12, s21, s22 = net.s[:, 0, 0], net.s[:, 0, 1], net.s[:, 1, 0], net.s[:, 1, 1]
        den = (1 - s11 * gs) * (1 - s22 * gl) - s12 * s21 * gs * gl
        h = s21 / den                                            # transfer with mismatched terminations
        gt = np.abs(h) ** 2 * (1 - abs(gs) ** 2) * (1 - abs(gl) ** 2)
        w = 2 * np.pi * self.f.f
        gd = -np.gradient(np.unwrap(np.angle(h)), w)
        band = (self.f.f >= CH5[0]) & (self.f.f <= CH5[1])
        gdb = 10 * np.log10(gt)
        return dict(gain_db=gdb, gd_s=gd, band=band,
                    gain_mid=float(np.interp(F_CENTER, self.f.f, gdb)),
                    gain_ripple=float(gdb[band].max() - gdb[band].min()),
                    gd_ripple_ps=float((gd[band].max() - gd[band].min()) * 1e12),
                    gd_mid_ps=float(np.interp(F_CENTER, self.f.f, gd) * 1e12))


def stats(vals):
    v = np.array(vals)
    return dict(median=float(np.median(v)), p95=float(np.percentile(v, 95)), max=float(v.max()))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--out', default='.', help='output directory (keep it outside the repo)')
    ap.add_argument('--draws', type=int, default=300, help='Monte Carlo draws of the unknown phases')
    ap.add_argument('--len', nargs='*', default=[], metavar='KEY=MM', help=f'override lengths: {list(LENGTHS)}')
    ap.add_argument('--sweep', default='0.5,1,2,3,5,7.5,10', help='lengths in mm for the sweep ("" = skip)')
    ap.add_argument('--sweep-key', default='pa_lna', help=f'which length to sweep: {list(LENGTHS)}')
    ap.add_argument('--seed', type=int, default=1)
    a = ap.parse_args()
    out = pathlib.Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    lengths = dict(LENGTHS)
    for kv in a.len:
        k, v = kv.split('=')
        assert k in lengths, f'unknown length {k}'
        lengths[k] = float(v)

    freq = rf.Frequency(5.5, 7.5, 2001, 'GHz')              # 1 MHz steps
    rng = np.random.default_rng(a.seed)
    ch = Chain(freq, lengths, rng)
    z0 = float(np.real(ch.ml.z0[np.argmin(abs(freq.f - F_CENTER))]))

    res = {'lengths_mm': lengths, 'stackup': STACKUP, 'track_z0_ohm_at_ch5': round(z0, 1),
           'terminations_rl_db': TERMINATIONS, 'draws': a.draws, 'states': {}}
    curves = {}
    for state in STATES:
        nominal = ch.evaluate(state, ch.draw_phases(zero=True))
        mc = [ch.evaluate(state, ch.draw_phases()) for _ in range(a.draws)]
        curves[state] = (nominal, mc)
        res['states'][state] = {
            'gain_mid_db': stats([m['gain_mid'] for m in mc]),
            'gain_ripple_db': stats([m['gain_ripple'] for m in mc]),
            'gd_ripple_ps': stats([m['gd_ripple_ps'] for m in mc]),
            'gd_mid_ps_spread': float(np.ptp([m['gd_mid_ps'] for m in mc])),
        }
    res['sources'] = ch.sources

    sweep = {}
    if a.sweep:
        for L in [float(x) for x in a.sweep.split(',')]:
            c2 = Chain(freq, dict(lengths, **{a.sweep_key: L}), np.random.default_rng(a.seed))
            sweep[L] = {s: stats([c2.evaluate(s, c2.draw_phases())['gd_ripple_ps']
                                  for _ in range(max(50, a.draws // 3))]) for s in ('TX', 'RX')}
        res['sweep'] = {'key': a.sweep_key, 'gd_ripple_ps': {str(k): v for k, v in sweep.items()}}

    (out / 'cascade_summary.json').write_text(json.dumps(res, indent=2))
    plot(out, freq, curves, sweep, a.sweep_key)

    print(f'track Z0 at CH5: {z0:.1f} ohm (0.35 mm on 210.4 um, Dk 4.4)')
    print('block sources:')
    for k, v in ch.sources.items():
        print(f'  {k:18s} {v}')
    print(f'\nCH5 {CH5[0]/1e6:.1f}-{CH5[1]/1e6:.1f} MHz, {a.draws} phase draws (median / 95th pct / max):')
    for s, r in res['states'].items():
        g, gr, gd = r['gain_mid_db'], r['gain_ripple_db'], r['gd_ripple_ps']
        print(f'  {s:7s} gain {g["median"]:6.2f} dB   ripple {gr["median"]:.2f} / {gr["p95"]:.2f} / {gr["max"]:.2f} dB'
              f'   GD ripple {gd["median"]:5.1f} / {gd["p95"]:5.1f} / {gd["max"]:5.1f} ps')
    if sweep:
        print(f'\n{a.sweep_key} length sweep, GD ripple across CH5, 95th pct (ps):')
        for L, v in sweep.items():
            print(f'  {L:5.1f} mm   TX {v["TX"]["p95"]:5.1f}   RX {v["RX"]["p95"]:5.1f}')
    n_ph = sum('PLACEHOLDER' in v for v in ch.sources.values())
    print(f'\n{n_ph} of {len(ch.sources)} blocks are PLACEHOLDERS: treat these numbers as an envelope, not a result.')
    print(f'wrote {out}/cascade_summary.json and cascade_*.png')


def plot(out, freq, curves, sweep, key):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fg = freq.f / 1e9
    fig, ax = plt.subplots(2, len(curves), figsize=(5 * len(curves), 7), sharex=True)
    for j, (state, (nom, mc)) in enumerate(curves.items()):
        g = np.array([m['gain_db'] for m in mc])
        d = np.array([m['gd_s'] for m in mc]) * 1e12
        for k, (arr, n, lab) in enumerate(((g, nom['gain_db'], 'gain (dB)'), (d, nom['gd_s'] * 1e12, 'group delay (ps)'))):
            a = ax[k, j]
            a.fill_between(fg, np.percentile(arr, 5, 0), np.percentile(arr, 95, 0), color='0.85', label='5-95 % of draws')
            a.plot(fg, np.median(arr, 0), color='C0', label='median')
            a.plot(fg, n, color='C1', lw=0.8, ls='--', label='phases = 0')
            a.axvspan(CH5[0] / 1e9, CH5[1] / 1e9, color='C2', alpha=0.08, label='CH5')
            a.set_ylabel(lab)
            a.grid(alpha=0.3)
            if k == 0:
                a.set_title(f'{state} (PLACEHOLDER models)')
            if k == 1:
                a.set_xlabel('GHz')
                d_band = arr[:, mc[0]['band']]
                a.set_ylim(np.percentile(d_band, 1) - 20, np.percentile(d_band, 99) + 20)
    ax[0, 0].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(out / 'cascade_states.png', dpi=110)
    plt.close(fig)
    if sweep:
        L = list(sweep)
        fig, a = plt.subplots(figsize=(6, 4))
        for s in ('TX', 'RX'):
            a.plot(L, [sweep[x][s]['p95'] for x in L], 'o-', label=f'{s} 95th pct')
            a.plot(L, [sweep[x][s]['median'] for x in L], 'o--', alpha=0.6, label=f'{s} median')
        a.axhline(33, color='r', lw=0.8, ls=':', label='33 ps = 1 cm')
        a.set_xlabel(f'{key} track length (mm)')
        a.set_ylabel('GD ripple across CH5 (ps)')
        a.set_title(f'{key} sweep (PLACEHOLDER models)')
        a.grid(alpha=0.3)
        a.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(out / f'cascade_sweep_{key}.png', dpi=110)
        plt.close(fig)


if __name__ == '__main__':
    main()
