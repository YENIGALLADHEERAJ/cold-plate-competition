# Reduced-order plate model results (cfd/plate_model.py, run via cfd/analysis2.py)

Model, not CFD. Grid 0.5 mm (within ~0.4 K of 0.25 mm). Energy balance: 1492.8 W in = 1492.8 W out.
Flow assumed: side port inlet -> plenum -> down into HBM-zone fins -> along Z under gaskets -> central slot -> out.

## Baseline
| Reading | T_GPU | T_HBM | dP fins |
|---|---|---|---|
| side port inlet (assumed) | 97.4 C | 60.7 C | 0.49 psi |
| centre slot inlet | 92.7 C | 68.4 C | 0.49 psi |
Total dP also includes ports/manifold (placeholder 0.15 psi, needs CFD).

## Temperature budget at the hottest cell (side port inlet)
- GPU (200 W/cm2): 45.0 inlet -> +10.1 coolant rise -> +8.9 convection -> +27.8 Cu base + TIM -> +5.5 die = 97.4
- HBM (50 W/cm2):  45.0 inlet -> +1.5 coolant rise -> +5.0 convection -> +7.9 Cu base + TIM -> +1.3 die = 60.7
Only convection (and part of the coolant rise) can be changed by the fin plate; TIM, baseplate and die are fixed.

## Sensitivity (side port inlet)
die 0.5/0.9 mm: GPU 95.7/99.0, HBM 60.5/61.0. Si k 90/150: GPU 100.5/95.4. h_eff x0.8/x1.2: GPU 99.2/96.1, HBM 61.6/60.1.
Entry-loss K 0.5..3: negligible effect.

## What-if: heat-transfer enhancement (FoM against this baseline)
| Zone | h x, dP x | T_GPU | T_HBM | dP fins | FoM |
|---|---|---|---|---|---|
| whole plate | 1.5, 2 | 94.6 | 59.3 | 0.96 | +0.077 |
| whole plate | 2.0, 3 | 93.0 | 58.5 | 1.44 | +0.124 |
| whole plate | 3.0, 6 | 91.2 | 57.6 | 2.84 | +0.173 |
| GPU zone | 2.0, 3 | 93.3 | 59.8 | 1.40 | +0.065 |
| HBM zone | 2.0, 3 | 97.1 | 59.2 | 0.52 | +0.068 |
| HBM zone | 3.0, 6 | 96.9 | 58.5 | 0.56 | +0.099 |

## 3-D unit-cell CFD (OpenFOAM 12 steady CHT, cfd/make_unitcell.py) vs Python marching solver
- Straight 0.1/0.1 mm fin, V=0.347 m/s, 40 W/cm2, same boundary conditions.
- Mean bottom-wall temperature: OpenFOAM 52.99 C (mid mesh) / 52.94 C (fine mesh), Python 52.66 C.
  CFD film+base rise above bulk is ~6.7 % higher; with the 2.1 K base conduction removed, CFD convective rise is
  ~13 % higher, i.e. h_eff(CFD) ~ 0.88 x h_eff(Python) ~ 158,000 W/m2K. The plate model is therefore slightly optimistic
  (h x0.8 sensitivity: GPU +1.8 K, HBM +0.9 K).
- Velocity field matches Poiseuille theory (mean, parabolic profile, viscous dissipation implies 2.31e5 Pa/m vs 2.28e5 theory;
  wall shear 11.3 Pa vs 11.4 Pa).
- UNRESOLVED: OpenFOAM's reported pressure gradient is 2.0x that value (4.6e5 Pa/m) in every setup tried (compressible and
  incompressible solvers, steady and transient, split and single-block mesh, different widths/heights). Do not use OpenFOAM
  p for dP until explained; use viscous dissipation / flow rate instead and cross-check.

## Icepak validation (icepak/validate_channel.py, Electronics Desktop 2025 R2 Student, scripted with PyAEDT)
Same straight-fin unit cell, plus 1 mm inlet/outlet plenums (zero padding crashes the Student solver).
70,400 cells (49,200 solid + 21,200 fluid), converged in 46 iterations.
| Quantity | Icepak | Python marching | OpenFOAM | Theory |
|---|---|---|---|---|
| dP over channel | 5.90 kPa (incl. plenum entry/exit) | 5.74 kPa (developed) | 11.3 kPa (suspect) | 5.6-5.8 kPa |
| Mean heated-face T | 52.70 C | 52.66 C | 52.94 C | - |
Icepak confirms the laminar-theory pressure drop, so the OpenFOAM pressure is wrong; heat transfer agrees across all three.
Icepak is now the reference tool for pressure drop. Scripting notes: use the native EditGlobalMeshRegion call and include
"Objects:=", ["Region"] (otherwise the fluid is not meshed); duplicate "Water(@320K)" for a fluid material.

## Icepak manifold slice (icepak/slice.py; half length, one half-pitch, ~223k cells, 4 cores)
Geometry: base, fins, gasket+block over 1.5<z<15.1, central slot, open HBM zone + plenum strip. Column-average heat flux
(GPU 70.9, HBM 38.2 W/cm2).
| | side-port inlet | centre-slot inlet |
|---|---|---|
| dP plenum <-> slot | 4.22 kPa (0.61 psi) | 4.14 kPa (0.60 psi) |
| channel flow fraction at z=16.75 / 18.75 / 21.25 mm | 0.30 / 0.09 / 0.02 | 0.38 / 0.10 / 0.03 |
| base-bottom T: z=1 / 15.75 / 24.25 mm | 62.0 / 56.4 / 61.3 C | 54.1 / 60.8 / 69.5 C |
- Water enters the HBM-zone fins within ~3 mm of the gasket edge; fins over most of the HBM footprint carry <10% flow.
- With a centre inlet the copper under the outer HBM is already 69.5 C, so the baseline would break the 70 C HBM limit ->
  strong evidence the side port is the inlet (still to be confirmed by the organizers).
- Plate model recalibrated to this slice: entry loss K_IN = 3 (rms error 0.036 on the flow split).

## Plate model v2 (coupled solid+coolant solve) - SUPERSEDES the v1 numbers further below
v1 alternated plate and coolant solves (10 Picard sweeps); in low-flow regions this never converged and the dead
zone was cooled by phantom 45 C water. v2 solves copper + coolant in one sparse system (exact upwind energy balance per
channel). Checked against the Icepak slice (same column-average heat, no die/TIM), base-bottom T(z):
| | v1 max error | v2 max error | v2 mean error |
|---|---|---|---|
| side-port inlet | -11.9 K | +3.0 K | +1.3 K (conservative) |
| centre inlet | -10.6 K | +1.3 K | +0.7 K |
H_SCALE = 1.0 (Icepak-consistent), K_IN = 3.

Baseline (real chip power map, side-port inlet): T_GPU 99.5 C, T_HBM 71.3 C (HBM peak now in the dead zone over the
outer HBM rows; model reads ~1-3 K hot there, so the real baseline is probably ~68-70 C).  Centre inlet: 93.0 / 79.1 C.

## Offset-strip fins (Icepak unit cells, full 24.6 mm length, same flow)  -> REJECTED
| | dP | mean heated-face T |
|---|---|---|
| straight | 6094 Pa | 52.71 C |
| OSF 1.0 mm strips | 6449 Pa (+6%) | 52.69 C |
| OSF 0.5 mm strips | 8050 Pa (+32%) | 52.77 C |
No heat-transfer gain at this scale (0.1 mm gaps, gap Re ~60); mesh-independent (0.1 vs 0.025 mm cells).

## Printed roof / slotted canopy over the HBM-zone fin tops  -> LEAD CONCEPT
Plate model v2 (FoM vs baseline 99.5 / 71.3 C):
| design | T_GPU | T_HBM | dP fins | FoM |
|---|---|---|---|---|
| solid roof 15.1-20 mm | 99.4 | 62.0 | 0.66 psi | +0.248 |
| solid roof 15.1-24 mm | 98.1 | 60.5 | 0.80 psi | +0.295 |
| slotted 0.5/0.1 mm over whole HBM zone (print-rule compliant) | 99.4 | 62.5 | 0.60 psi | +0.234 |
| graded slots (0.5/0.1, open beyond 25 mm) | 99.3 | 62.2 | 0.60 psi | +0.242 |
| slotted + fins 0.1 gap / 0.167 fin | 99.0 | 61.9 | 0.79 psi | +0.253 |
Slot details hardly matter (+0.232 .. +0.242): robust to manufacturing tolerance.
Icepak slice confirmation (base-bottom T, column-average heat):
| | max base T in HBM zone | dP slice |
|---|---|---|
| no roof | 61.3 C | 4.22 kPa |
| solid roof 15.1-20 | 53.9 C | 5.53 kPa |
| solid roof 15.1-24 | 53.7 C | 6.62 kPa |
| SLOTTED canopy 0.4/0.1 over 15.1-26.075 (rule-compliant) | 54.5 C | 5.14 kPa (0.75 psi) |
Slotted canopy: channel flow now tapers 1.0 -> 0.04 across the whole HBM zone (was ~0 beyond 18.5 mm); plate model
after-canopy T(z) within ~0.5 K of Icepak.
Robustness (plate model v2): canopy helps in both flow directions (side inlet +0.242; centre inlet +0.203, HBM 79.1 ->
69.2 C, i.e. back under the 70 C limit).  Canopy must start at the gasket edge (open band 0.5 / 1.0 mm: +0.204 / +0.176);
end position 23-26 mm is irrelevant (+0.233..+0.239).  With canopy, extra h (x1.5) adds only +0.004 (HBM zone) or
+0.029 (GPU zone, no physical way found yet).  Remaining budgets: HBM peak (inner edge, 50 W/cm2) coolant +3.0, conv +4.9,
Cu+TIM +8.0, die +1.3 -> 62.3 C; GPU peak (200 W/cm2) coolant +12.0, conv +9.0, Cu+TIM +27.8, die +5.5 -> 99.3 C.
Best estimate of the real gain (allowing for the model's ~2.6 K hot baseline dead zone): FoM ~ +0.19 .. +0.24.
  ** SUPERSEDED by the full-stack Icepak check below: realistic gain is ~ +0.15. **

## Full-stack Icepak hot-column check (icepak/slice_stack.py, die 0.7 mm k=120 + TIM 0.2 mm k=20 + Cu base; column x=-3.75, x-uniform)
Die-face temperature, Icepak vs plate model in matching column mode (cfd/stack_vs_plate.py):
| | GPU peak | HBM peak | slice dP |
|---|---|---|---|
| baseline: Icepak | 101.7 C | 63.9 C | 4.21 kPa |
| baseline: plate model | 98.8 C | 70.6 C | |
| canopy: Icepak | 101.6 C | 59.8 C | 5.17 kPa (+0.14 psi) |
| canopy: plate model | 98.7 C | 59.2 C | |
- With the canopy the plate model matches Icepak within 0.3-0.8 K in the HBM zone and ~-3 K at the GPU peak.
- WITHOUT the canopy the plate model over-predicts the HBM dead zone by 6.7 K (70.6 vs 63.9 C): the real baseline HBM
  peak is ~64 C, not 71 C, so the canopy's HBM gain is -4.1 K (Icepak), not -11.5 K (plate model).
- FoM from the Icepak numbers: 0.3*(0.1/56.7) + 0.7*(4.1/18.9) = **+0.15**.  GPU unchanged (-0.1 K).
- RISK: Icepak puts the GPU hot-cell die face at ~101.7 C in this x-uniform column (limit 100 C); real chips (cooler
  neighbours spread heat in x) are probably 2-3 K lower, and die thickness/Si k are uncertain (+-3 K), but GPU compliance is
  NOT demonstrated for the baseline or any design.  Next lever: GPU-zone heat transfer / coolant temperature.
Plate model reproduces the Icepak T(z) changes within ~1-3 K but overstates the peak reduction by ~20% and shows a
~1.4 K GPU-zone benefit that Icepak does not -> treat GPU as unchanged by roofs.
Heat-transfer enhancement alone (h x2, dP x3) with model v2: HBM zone -0.047, GPU zone +0.042, whole plate -0.005.

## Design-lever studies (v1 model - OUTDATED, kept for the record) (calibrated plate model, side-port inlet, FoM vs baseline 97.5 / 61.0 C, 0.50 psi fins)
- Printed roofs over the HBM-zone fin tops (force deeper entry): all worse (FoM -0.003 to -0.043). The HBM peak is on the
  GPU-adjacent edge (50 W/cm2 rows), which already gets fresh water; roofs delay it.
- Heat-transfer enhancement (h x2, dP x3): band 13-18 mm +0.063; HBM zone +0.074 (0.54 psi); GPU zone +0.065 (1.41 psi);
  whole plate +0.130 (1.45 psi).  -> Target: ~2x heat transfer everywhere, pressure budget allows it.

## Not modelled / open
- Which port is the inlet (ask the organizers).
- x-maldistribution from the plenum, jet/slot behaviour, port losses: need full-geometry CFD.
- h and friction for any non-straight fin (offset strips, wavy, pins, lattices): need validated 3-D unit-cell CFD.

## GPU lever study: x-redistribution of channel flow (plate model, upper bound)
GPU column power varies 0-83 W across x (see powermap), so flow weighted toward hot columns was tested (fx_study.py; plate_model.run(fx_fun=...), mean flow preserved, h unchanged = optimistic).
- Flow weighted to GPU load only: GPU -2.5 to -3.4 K, HBM +2.7 to +6.9 K (some columns would need ~0 flow: not buildable).
- GPU + HBM load weighting: GPU -1.4 to -2.6 K, HBM -0.1 to +1.5 K.
- FoM value: GPU 1 K = 0.005, HBM 1 K = 0.037, so any HBM loss wipes out the GPU gain. Realistic (buildable) gain <1.5 K. NOT pursued.
- Other GPU levers closed: fin gap/thickness already at the 0.1 mm minimum, 2 mm fin height fixed by the envelope, offset strips no gain, base/TIM/die fixed. Pressure headroom (0.7 of 4 psi) cannot be spent because the flow rate is fixed.
- Conclusion: GPU hot-spot temperature is set by the fixed stack (Cu+TIM+die ~33 K); our design matches the baseline there (+/-0.1 K). Compliance is a modelling-assumption question common to baseline and design: report GPU with its uncertainty and ask the organizers (die thickness / TIM) in organizer_email.md.

## Devil's advocate: flow-direction robustness (dir_check.py, plate model)
Prior K-16 competition (2025-26) used split flow entering at the top centre and flowing laterally to the outlets, so the centre port could be the inlet this year too.
- side_in:   baseline GPU 99.5 / HBM 71.3; canopy GPU 99.3 / HBM 62.4; FoM +0.239 (model; Icepak-corrected ~ +0.15)
- center_in: baseline GPU 93.0 / HBM 79.1; canopy GPU 93.0 / HBM 69.3; FoM +0.202 (model)
- The canopy helps in BOTH directions (robust). Under center_in the baseline HBM (79 C, still ~72 C after the known 6.7 K over-prediction) would exceed the 70 C limit, which argues side_in is the intended direction.
- Public info: past K-16 winners' designs are not described on the site (only box.com white papers of 2025 finalists, not fetchable here: MSAM-MDAM winner, Chilly Platter, Aero Product, CUHK MAE; 2026 champion "MicrpAero"). Download them manually in a browser and read them for the format and level of detail judges reward.
- Related literature: Bazmi et al., Cell Reports Physical Science 2026, DOI 10.1016/j.xcrp.2026.103272 (topology-optimised ECAM copper fins; up to 32% better cooling / 68% lower dP vs rectangular fins). No open-source code identified.

## 2026-11-18 debug pass (supersedes the GPU-risk conclusions above)
- Flow direction CONFIRMED from guidance p.1 diagram: "Inlet flow" label sits on the edge fitting (port B, plenum over HBM), "Outlet flow" on the central fitting. side_in is correct.
- GPU plate-vs-Icepak 3 K gap = plate-model bug: die "face" node sat half a Si sub-layer (0.175 mm) above the heated face. Fixed (heater-face correction in solve_plate); plate now 102.4 vs Icepak 101.8 C (0.7 mm die, column x=-3.75). Also stack_vs_plate compared Icepak Cu-BOTTOM with plate Cu-TOP; plate now exports T_cu_bot.
- Competition metric = max over 2x2 mm RTD cells (guidance p.2). Added plate_model.sensor_max() and icepak/rtd.py (row means); ~0.5-0.7 K below point maxima.
- The 0.7 mm chips come from Assembly.stp (y 4.6-5.3). Guidance simulation inputs list only the 0.2 mm k=20 TIM. With 0.7 mm Si + face heating the BASELINE GPU is ~101.5 C (over the limit) -> primary model = heat flux at the TIM (guidance inputs); 0.7 mm die reported as sensitivity. Question added to organizer_email.md.
- Icepak (TIM-only, x=-3.75): baseline GPU 92.5 / HBM 61.8; canopy_A GPU 92.5 / HBM 57.1, slice dP 4.21 -> 5.17 kPa, FoM 0.196.
- Canopy optimisation in Icepak (14 variants, icepak/summ.py): gain rises with blockage and saturates at HBM ~57.0 (0.467-0.5 mm strips, 0.1 mm slots, band 15.1-23..25). canopy_A kept (FoM within 0.005 of best, not on the 0.5 mm limit, CAD already verified).
- Mechanism (Icepak channel velocity): baseline inflow enters within ~2 mm of the gasket edge; channels over z>19 mm have <0.03 m/s. Canopy: 0.1-0.5 m/s along the whole HBM band.
- Manifold + 2 barbed elbows (bore 5.59 mm from Assembly.stp): ~6.9 kPa estimate -> total ~1.6-1.75 psi, no penalty.
- Plenum maldistribution: dynamic head ~0.1 kPa vs 4-5 kPa fin dP -> <3% flow non-uniformity (hand estimate).
- STEP: cad/canopy_A_step.zip 28.6 MB (from 212 MB), CRC verified.
- Icepak copper = 400 W/mK (library); printed 380 -> ~+0.5 K GPU, FoM unaffected.
- Table I pipeline: icepak/jobs_final.txt (26 columns x 2 designs + 0.7 mm die sensitivity + z-mesh study) -> paper/compute_results.py -> paper/build_paper.py.

## 2026-11-18 "rip and redesign" review (ceiling.py, trunk_fin.py, fx_canopy.py)
- Plate model reproduces Icepak at the HBM-limiting column x=-21.08 for the canopy (HBM 61.6 vs 61.6, GPU 80.2 vs 79.4; TIM-only).
- Ceiling at that column: h x1.25 -> HBM 60.9, x1.5 -> 60.4, x2 -> 59.7, x100 (perfect convection) -> 57.5. Local boost in z 11-19 gives the same as global: the remaining HBM excess is the GPU-edge (8 W cells, z 13-15) heat crossing the fixed Cu baseplate into the first HBM row + TIM + Cu. Max further HBM gain even with perfect convection ~4 K.
- Fins are conduction-limited (fin efficiency ~0.42 at 0.1 x 2 mm). Trunk/split fins (root 0.3-0.5 mm, n=2-3 tips) lose 5-26% base-referred conductance vs plain 0.1/0.1 (surface loss > root gain). Thicker or wider-gap straight fins are also worse. 0.1/0.1 is the optimum under the print rules.
- Flow shift toward the GPU-edge columns (|x| 14-22) with the canopy: dFoM -0.007 (x1.25), -0.016 (x1.5), -0.044 (x2). Rejected.
- Full-map plate model puts the canopy HBM hotspot at H2 col 0 (x~-12, first row next to GPU1); Icepak columns -13.08/-11.08 are in the sweep.
- Verdict: no architecture beats canopy_A under the fixed manifold/baseplate/TIM and 0.1 mm minimum feature; keep it.

## 2026-11-18 final Icepak column sweep (26 columns x 2 designs, TIM-only chip model, RTD 2-mm row means)
- Baseline: T_GPU 97.84 C (x=+/-7..9), T_HBM 65.56 C (x=+/-7..9), dP 1.61 psi (fins 4.21 kPa + manifold/fittings est. 6.87 kPa)
- canopy_A: T_GPU 97.76 C, T_HBM 62.45 C (x=+/-7..9), dP 1.75 psi
- FoM = 0.106. Mirror columns agree exactly (sanity check).
- The HBM-limiting columns are the 83 W GPU columns: the first HBM row picks up GPU heat through the baseplate. Away from GPU influence the canopy gives 4.7 K (x=-5..5) vs 3.1 K at the limiting column.
- GPU margin to the 100 C limit is only ~2.2 K even in the TIM-only model (baseline and design alike).
- 0.7 mm Si die sensitivity (CAD chips, heat at active face), worst column x=+/-7: baseline GPU 106.6 / HBM 69.0; canopy GPU 106.5 / HBM 65.4. Both exceed the GPU limit in this chip model, so the limit is set by the chip stack. The canopy still gives HBM -3.6 K. (x=+3.07 canopy d0.7 job keeps failing on open; it mirrors x=-3.08, so it is redundant.)

## 2026-11-18 second redesign pass at the true limiting columns (x = +/-7..9, 83 W GPU columns)
- Both maxima sit there: GPU at the 8 W row centred on the outlet slot (z -1..1, hottest coolant), HBM at the first HBM row next to the GPU-edge 8 W cells (z 13-15).
- Plate model reproduces Icepak there (canopy GPU 97.9 vs 97.8, HBM 62.4 vs 62.45). Ceiling: h x1.5 -> GPU 95.2 / HBM 60.8; h x100 -> GPU 89.9 / HBM 57.5 (same HBM floor as x=-21: conduction-limited).
- Outlet splitter ridge (copper, 1.0 mm tall, 0.5 mm wide at z=0): GPU +0.2 K (worse). The GPU peak is the 8 W cell in the hottest coolant, not flow stagnation. Rejected. (Note: ridge with a fine mesh region fails the student mesh-size check; global mesh works.)
- Flow shift toward |x| 3.5-12.5 or 5.5-10.5 (x1.25-1.5): dFoM +0.000 to +0.007; the maxima move to neighbouring cells. Rejected.
- Verdict unchanged: canopy_A is the optimum in this design space. FoM 0.106 (Icepak, worst column, TIM-only).

## 2026-11-18 submission hardening
- Print tolerance at the limiting column (slot +/-1 px): HBM 62.07 (0.067 mm slot; not printable, below the 0.1 mm minimum) / 62.72 (0.133 mm) vs 62.45 nominal -> FoM ~0.095-0.12.
- CAD drop-in: provided Baseline_Fin_Plate.stp and cad/baseline_regen.step differ by 0.0000 mm3 (boolean, both ways); canopy_A = baseline + 55.4 mm3, same frame.
- Bug fixed: slice_stack2.py closed projects without saving after solve, so solved fields were discarded (only exported .fld/json kept). Now saves after solve. The 4 submission projects were re-solved and archived with results (32-37 MB .aedtz each).
- submission/: CAD/canopy_A_step.zip, CAD/Assembly_provided.stp, simulation/ (4 solved .aedtz, scripts, results.json, column CSV, figures), simulation_files.zip (100 MB), README.md. Paper not built (waiting for the team's go-ahead).

## 2026-11-19 verification of remaining assumptions
- Manifold geometry extracted from Assembly.stp (manifold/extract.py, fluid_info.py): inlet bore 5.588 mm at x=-34.575 -> 8.44 mm square chimney -> plenum y 17.5-20.5 (3 mm) over the whole plate (x -40.1..27.1, z +/-26.1) -> 11 mm wide HBM openings (z 15.07-26.07) down to the fins; outlet: slot |z|<1.5 widening to +/-4.22 -> 8.44 mm chimney -> 5.588 mm bore at x=0.
- 3-D Icepak manifold CFD with porous fin blocks: abandoned. Loss-curve resistance fails to create; device-resistance test ducts crash the student solver ("Engine terminated unexpectedly", "Failed to obtain mesh size for ... Student mesh limit check").
- 1-D dividing-manifold model (manifold/plenum_1d.py; plenum 3 x 52.15 mm, inlet Re ~2460, fins 5.17 kPa linear): column flow spread 0.99% (full momentum recovery), 0.46% (half), 0.07% (friction only); x=+/-8: within 0.2%. Uniform-flow column assumption confirmed (~0.1 K effect).
- Canopy V underside bound (extra 0.05 mm blockage over the outer half-gap, x=7.07): HBM 62.44 vs 62.45, GPU 97.77 vs 97.76, dP 5.14 vs 5.17 kPa. Flat-roof model adequate.

## 2026-11-20 organizers' correction (guidance revised Nov 19, 2026)
- dP = P_inlet - P_outlet (positive), penalty positive and subtracted. Only other change: datasheet link removed. Denominators (T_baseline - T_inlet) unchanged from v4.
- Our numbers already used P_inlet - P_outlet (Icepak inlet pressure vs 0 Pa outlet + manifold estimate): FoM 0.106 unchanged, dP 1.61 / 1.75 psi, no penalty.
- Paper: template FoM text corrected to P_inlet - P_outlet (build_paper.py), pressure-drop paragraph states the convention, reference [1] cites the Nov 19 revision.
