"""ngspice testbenches for the UWB front-end control and supply (bay-station/uwb_frontend.kicad_sch).
1. AGC edge: GPIO4 -> R6x1 12k -> AGC, R6x3 15k to GND, pin C (+ optional added C). QM14070 DS Rev G wants
   AGC rise time 400-500 ns (Recommended Operating Conditions).
2. Power on/off: +3V3 soft-start ramp (TPS62A02 1 ms, SLUSEG9E), GPIO4 Hi-Z at reset (DW3000 DS v1.1 Table 2
   'I Defaults to input'), firmware sets PA mode, then +3V3 removed with GPIO4 still high (worst case).
   AGC node has the fitted 27 pF C6x8 plus ~2 pF pin.
3. PA load step on +3V3: behavioural TPS62A02 calibrated to SLUSEG9E Fig 8-23 (0.3->1 A step, ~20 mV dip by eye).

Usage: python3 scripts/rf/uwb_frontend_ngspice.py   (needs ngspice on PATH; netlists, waveforms and
results.json go to a temp dir, printed at the end). Results recorded in bay-station/uwb_frontend_notes.md.
"""
import itertools, pathlib, re, subprocess, json, tempfile
W = pathlib.Path(tempfile.gettempdir()) / 'uwb_frontend_ngspice'; W.mkdir(exist_ok=True)

def run(name, net):
    p = W / f'{name}.cir'; p.write_text(net)
    out = subprocess.run(['ngspice', '-b', str(p)], capture_output=True, text=True).stdout
    meas = {m.group(1).lower(): float(m.group(2)) for m in re.finditer(r'^\s*(\w+)\s*=\s*([-+0-9.eE]+)', out, re.M)}
    return meas, out

res = {}
# ---------- 1. AGC edge ----------
def agc(cadd, cpin, rtop=12e3, rbot=15e3, vgpio=3.3):
    vf = vgpio * rbot / (rtop + rbot)
    net = f"""* AGC edge
Vg g 0 PWL(0 0 100n 0 102n {vgpio})
R1 g agc {rtop}
R2 agc 0 {rbot}
C1 agc 0 {cpin + cadd}
.tran 0.2n 4u
.meas tran t10 when v(agc)={0.1*vf} rise=1
.meas tran t90 when v(agc)={0.9*vf} rise=1
.meas tran t12 when v(agc)=1.2 rise=1
.end
"""
    m, _ = run(f'agc_{cadd*1e12:.0f}_{cpin*1e12:.0f}', net)
    return dict(rise_ns=(m['t90'] - m['t10']) * 1e9, to_1v2_ns=(m['t12'] - 100e-9) * 1e9)

res['agc_now'] = {f'cpin={c}pF': agc(0, c * 1e-12) for c in (1, 3, 5)}
for cadd in (27e-12, 30e-12, 33e-12):
    rows = []
    for rt, rb, cc, cp in itertools.product((0.99, 1.01), (0.99, 1.01), (0.95, 1.05), (0, 5e-12)):
        r = agc(cadd * cc, cp, 12e3 * rt, 15e3 * rb)
        rows.append(r)
    res[f'agc_add_{cadd*1e12:.0f}pF'] = dict(rise_ns=[round(min(r['rise_ns'] for r in rows)), round(max(r['rise_ns'] for r in rows))],
                                            to_1v2_ns=[round(min(r['to_1v2_ns'] for r in rows)), round(max(r['to_1v2_ns'] for r in rows))])

# ---------- 2. Power on / off ----------
net = f"""* power on/off: VCC (+3V3) vs AGC
* +3V3: 0.1 ms -> soft start to 3.318 V by 1.17 ms; hold; removed at 5 ms (falls in 0.2 ms)
Vcc vcc 0 PWL(0 0 0.1m 0 1.17m 3.318 5m 3.318 5.2m 0)
* GPIO4: Hi-Z input from reset (10 Meg leakage), driven high by firmware at 3 ms and still high at power-off
Sw gpio vcc ctl 0 swmod
Vctl ctl 0 PWL(0 0 3m 0 3.001m 1)
.model swmod sw(vt=0.5 ron=50 roff=1e12)
Rleak gpio 0 10Meg
R1 gpio agc 12k
R2 agc 0 15k
C1 agc 0 29p
.tran 1u 6m
.meas tran agc_max_before_3ms max v(agc) from=0 to=2.9m
.meas tran agc_on avg v(agc) from=3.5m to=4.9m
.meas tran agc_at_vcc_2v5_falling find v(agc) when v(vcc)=2.5 fall=1
.control
run
wrdata {W}/powerseq.txt v(vcc) v(agc)
.endc
.end
"""
m, _ = run('powerseq', net)
res['power_sequence'] = m

# ---------- 3. PA load step ----------
def buck(cout_eff, steps, vout, extra='', tstop='60u', name='step'):
    # Behavioural buck: ideal source, 14 mOhm DC droop, loop as 40 nH || 0.06 ohm (calibrated below), then output cap.
    return f"""* {name}
Vref ref 0 {vout}
Rdc ref a 14m
Lloop a out 40n
Rdmp a out 0.06
Cout out co {cout_eff}
Resr co 0 3m
{extra}
{steps}
.tran 2n {tstop}
"""

# 3a calibration against TI Fig 8-23 (VOUT 1.8 V, 22 uF nominal, 0.3 -> 1 A; ~20 mV dip read by eye)
cal = buck(22e-6 * 0.8, 'Iload out 0 PWL(0 0.3 10u 0.3 11u 1.0)', 1.8, name='cal') + """.meas tran vmin min v(out) from=10u to=40u
.meas tran vpre avg v(out) from=5u to=9u
.end
"""
m, _ = run('cal', cal)
res['calibration_fig8_23_dip_mV'] = round((m['vpre'] - m['vmin']) * 1e3, 1)

def pa_step(n_pa, r600=0.05, tag=''):
    extra = f"""* +3V3 copper U8 -> anchor area (estimate: ~50 mm of 0.5 mm track over GND)
Rtr out x 30m
Ltr x anc 15n
* rest of +3V3 load: 4 DW3210 RX 288 mA + ~70 mA other, steady (handoff/power.md)
Ibase anc 0 0.36
* R6x0 0R link (Yageo jumper <= 50 mOhm) and PA decoupling: 2 x 4.7 uF 0603 (~2.5 uF each at 3.3 V) + 2 x 1 nF
* n_pa PAs in parallel, each with its own link and caps
Rlink anc pa {r600/n_pa}
Cpa1 pa p1 {5e-6*n_pa}
Rpa1 p1 0 {5e-3/n_pa}
Cpa2 pa 0 {2e-9*n_pa}
* PA: 145 mA quiescent, 155 mA at Psat (QM14070 DS Rev G); ramps in 305 ns (bypass -> PA switching time)
Ipa pa 0 PWL(0 0 20u 0 20.305u {0.155*n_pa} 40u {0.155*n_pa} 40.223u 0)
"""
    net = buck(11e-6, '', 3.318, extra, tstop='70u', name=f'pa{n_pa}') + """.meas tran out_pre avg v(out) from=15u to=19u
.meas tran out_min min v(out) from=19u to=45u
.meas tran anc_min min v(anc) from=19u to=45u
.meas tran pa_min min v(pa) from=19u to=45u
.meas tran anc_pre avg v(anc) from=15u to=19u
.control
run
wrdata {W}/pastep{n}.txt v(out) v(anc) v(pa)
.endc
.end
""".replace('{n}', str(n_pa)).replace('{W}', str(W))
    m, _ = run(f'pastep{n_pa}{tag}', net)
    return dict(u8_out_pre_V=round(m['out_pre'], 4), u8_dip_mV=round((m['out_pre'] - m['out_min']) * 1e3, 1),
                anchor_node_pre_V=round(m['anc_pre'], 4), anchor_min_V=round(m['anc_min'], 4),
                anchor_dip_mV=round((m['anc_pre'] - m['anc_min']) * 1e3, 1), pa_vcc_min_V=round(m['pa_min'], 3))

res['pa_step_one_PA'] = pa_step(1)
res['pa_step_four_PAs'] = pa_step(4)
(W / 'results.json').write_text(json.dumps(res, indent=2))
print(json.dumps(res, indent=2))
print('work dir:', W)
