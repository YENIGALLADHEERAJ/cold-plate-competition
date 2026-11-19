# 360° design review: slotted-canopy fin plate (2026-11-18, updated after the full 26-column sweep)

Readiness lenses used: TRL = technology, ARL = adoption (DOE Adoption Readiness Level), BRL = business, FRL = financial/funding.

## 1. What actually limits the FoM (physics ceiling)
| Term (hottest HBM sensor, worst column x = -21 mm, TIM-only model) | Status |
|---|---|
| TIM 0.2 mm, k = 20 (given) + 2 mm rolled-Cu baseplate (fixed) | fixed by rules |
| GPU-edge 8 W cells (z 13-15 mm) spilling heat through the baseplate into the first HBM row | fixed by baseplate |
| Coolant caloric rise at the boundary (~2-3 K) | set by fixed 2.25 L/min |
| Convection (fins + canopy) | the only design lever |

- Perfect convection (h x100) would lower the worst HBM from 61.6 to 57.5 C, only 4.1 K. Doubling h (not achievable at the 0.1 mm minimum feature) gives 1.9 K.
- The 0.1 x 2 mm fins are conduction-limited (fin efficiency ~0.42): trunk/split fins lose 5-26% of conductance, and thicker or wider-pitch fins also lose. Plain 0.1/0.1 is the optimum under the print rules.
- Flow redistribution toward the hot columns costs FoM (-0.007 to -0.044). Offset strips gave no gain (earlier Icepak study). Pressure headroom (about 2.3 psi) cannot buy heat transfer at a fixed flow rate in laminar flow with conduction-limited fins.
- The baseline's weakness is the stagnant HBM band (inflow enters within 2 mm of the gasket edge). The canopy removes it, which is the dominant recoverable gain in this problem. Verdict: no "rip-and-replace" architecture beats canopy_A within the rules; keep it.

## 1b. Second pass at the true limiting columns (x = ±7-9 mm, 83 W GPU columns)
Full sweep (Icepak, TIM-only): baseline GPU 97.8 / HBM 65.6 C, canopy GPU 97.8 / HBM 62.5 C, dP 1.61 / 1.75 psi, **FoM 0.106**.
- Both maxima sit in the same columns: the GPU at the 8 W row on the outlet line (hottest coolant), the HBM at the first row next to the GPU-edge 8 W cells.
- HBM floor there is again 57.5 C with perfect convection (conduction-limited). Realistic h x1.5 would give 1.6 K, and no printable geometry delivers it (fins already optimal).
- Tested and rejected: outlet splitter ridge (GPU +0.2 K), flow shift toward the limiting columns (dFoM <= +0.007).
- The competitive edge left is not a different geometry. It is robustness (flow direction, chip model, print), honest uncertainty, and the AM story.

## 2. Readiness
**TRL (now ~4, simulation-validated):** Icepak conjugate CFD of every power column (baseline and design), mesh study (HBM gain changes 0.09 K), channel validation vs laminar theory, plate model matching Icepak within 1 K for the design. Gaps: x-uniform column assumption (conservative), no full-3D plenum CFD (hand estimate: under 3% maldistribution). TRL 5 would be the Fabric8Labs print plus the NED3 test.

**ARL (interoperability, adoption by Fabric8Labs and the judges):** drop-in with the fixed manifold, gasket, TIM and baseplate. Gain holds in either flow direction (+0.20 / +0.24 model) and with either chip model (HBM -4.1 K with the 0.7 mm CAD die). Every feature is on the 33⅓ µm grid, the canopy is self-supporting (45° V), and the fin field is the baseline's (same print risk class). Risks: 0.1 mm slots and debris (same class as the baseline 0.1 mm gaps); the 212 MB STEP file (zipped 28.6 MB).

**BRL (value proposition):** targets the memory (HBM), which is the thermally weak, 70%-weighted component. A retrofit rule for any open-top plenum manifold: add a distributed entry resistance. It costs about +0.14 psi of fin pressure drop, which pumping hardly notices. It generalizes to production cold plates with top-fed open zones.

**FRL (cost and effort):** the canopy adds about 0.4% copper (about 57 mm³), so ECAM build time is essentially unchanged. Ansys Student and open-source tools were used, so no licence spend.

## 3. Interoperability checklist (design must work with...)
- [x] fixed manifold, plenum, gasket and central slot
- [x] either inlet assignment (confirmed side inlet from guidance p.1)
- [x] either chip model (TIM-only per guidance inputs; 0.7 mm Si die from CAD)
- [x] ECAM DfAM rules (grid, 0.1-0.5 mm features, 20° overhang, ≥30 µm layers)
- [x] standard STEP pipeline (single valid solid, re-import verified)
- [ ] full-3D confirmation of the column results (optional: needs more than the student licence)

## 4. Where to spend the remaining weeks (highest value first)
1. DONE: 26-column Icepak sweep -> Table I from the worst column (FoM 0.106).
2. Send organizer_email.md now: the GPU margin is only ~2.2 K in the TIM-only model, and with the 0.7 mm CAD die both baseline (106.6 C) and design (106.5 C) exceed 100 C.
3. Submission package: base+fin STEP (zipped), assembly set, .aedtz archives, scripts.
4. Paper, when you give the go-ahead.
