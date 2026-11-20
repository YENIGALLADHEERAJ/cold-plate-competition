# Project context: 2026-27 ASME K-16 / IEEE ITherm Cold Plate Competition

Last updated: 2026-11-18. Deadline: **Jan 4, 2027, 11:59 pm ET** (plan to submit by Jan 2).
Project folder: `D:\Cold Plate Competition\`

## 1. The problem
Design an additively manufactured (Fabric8Labs ECAM, pure copper) fin plate for a liquid cold plate cooling a GPU/HBM test vehicle.
- Only the **fin plate** may change (54.1 x 52.15 x 2 mm design space on the unmodified 78 x 78 x 2 mm baseplate). Manifold, gasket, baseplate stay fixed.
- Guidance revised Nov 19, 2026 (`2026-2027-ASME-Cold-Plate-Design-Competition-Guidance_19112026.pdf`): dP = P_inlet - P_outlet (positive); our numbers already follow it.
- Inputs: water, 2.25 L/min, 45 C inlet, 0.2 mm TIM at 20 W/m-K. Power: 1492.8 W total (GPU hot cells 8 W per 2x2 mm cell = 200 W/cm2; HBM peak 2 W/cell).
- **FoM** = 0.3*(Tgpu_base - Tgpu)/(Tgpu_base - Tin) + 0.7*(Thbm_base - Thbm)/(Thbm_base - Tin) - 0.1*max(dP - 4 psi, 0). Baselines come from our own simulation of the provided fin plate. Disqualified if T_GPU > 100 C or T_HBM > 70 C. The temperature is the max over the 2x2 mm RTD cells.
- Print rules: 33 1/3 um XY grid, min feature 0.1 mm, max positive XY feature 0.5 mm, Z layers >= 30 um, overhang >= 20 deg from the XY plane, STEP submission.
- Scoring: predicted FoM + analysis, innovative AM use, communication (white paper 3-4 pages on the template). Best designs get printed and tested; finalists present at IEEE ITherm 2027 (Denver, June 1-4, 2027; the guidance PDF says "May", the website says June).

## 2. What we found (key facts)
- **Flow direction confirmed** from the guidance diagram: edge fitting (x ~ -34.6) = inlet into the plenum over the HBM zones; central fitting = outlet. Water drops into the fins in the open HBM zones (|z| > 15.1), flows toward the centre under the gaskets (|z| 1.5-15.1), exits via the central slot.
- **Baseline fins**: 271 fins, 0.1 mm thick, 0.1 mm gaps, 2 mm tall (already at the minimum feature size), laminar Re ~ 120.
- **Baseline weakness**: in the open HBM bands ~80% of the inflow enters within 2 mm of the gasket edge, so the outer ~60% of each HBM die sits in nearly stagnant water.
- Fins are conduction-limited (efficiency ~0.42). Even perfect convection would lower the worst HBM by only ~5 K (fixed TIM, baseplate and GPU-to-HBM spreading).
- The limiting columns are the 83 W GPU columns at x = +/-7..9 mm: GPU peak = the 8 W row on the outlet line (hottest coolant); HBM peak = first HBM row beside the GPU edge 8 W cells.
- **Chip model ambiguity**: Assembly.stp has 0.7 mm chips, but the guidance lists only the TIM. Primary model = heat flux at the TIM (guidance inputs). With a 0.7 mm Si die (k=120) heated at the active face, baseline GPU = 106.6 C and design 106.5 C (both over 100 C), so the limit is set by the chip stack, not the plate.

## 3. The design: "canopy_A"
Provided straight fins (unchanged) + a **slotted copper canopy** across the fin tips over both HBM bands (15.1 <= |z| <= 25.0 mm): strips 0.4667 mm (14 px), slots 0.1 mm (3 px), 18 strips per band, 0.1 mm thick at the gap centre with a self-supporting 45 deg V underside. It spreads the inflow along the whole HBM band (like a manifold-microchannel inlet). Plate = baseline + 55.4 mm3, same coordinate frame as the provided plate (boolean check: 0.0000 mm3 difference for the regenerated baseline). One valid solid, 14,800.6 mm3, passes all DfAM checks.

## 4. Results (Icepak, 26 power-map columns x 2 designs, TIM-only model, RTD-cell maxima)
| | T_GPU (C) | T_HBM (C) | dP (psi) |
|---|---|---|---|
| Baseline | 97.84 | 65.56 | 1.61 |
| canopy_A | 97.76 | 62.45 | 1.75 |
**FoM = 0.106.** dP = Icepak plenum-to-slot + estimated 6.87 kPa for manifold and fittings (no penalty; limit 4 psi).
- Away from GPU edge heating (x = -5..5) the canopy lowers HBM by 4.7 K; at the limiting columns 3.1 K.
- Mesh study (axial cell 0.3 -> 0.15 mm): HBM gain changes 0.09 K.
- Print tolerance (slot +/-1 px): T_HBM 62.07 / 62.72 vs 62.45 -> FoM ~0.095-0.12.
- Robust to flow direction (model: +0.20 center-inlet vs +0.24 side-inlet before Icepak correction) and to the chip model (HBM -3.6 K with the 0.7 mm die).
- **Rejected** (all tested): offset-strip fins (no gain), trunk/split/thicker fins (lose 5-26% conductance), flow redistribution to hot columns (dFoM <= +0.007), outlet splitter ridge (GPU +0.2 K), 19 canopy variants (graded, open gap, narrower/wider; canopy_A is the best printable), GPU-lever concepts.
- Past K-16 winners' designs are not described publicly (only box.com white papers of 2025 finalists, not fetchable); no open-source topology-optimisation code found.

## 5. Tools and models
- **Ansys Icepak 2025 R2 Student** (scripted via PyAEDT): trusted tool for pressure drop and conjugate heat transfer; limits: mesh size, 4 cores, one session. Column-slice models (half-pitch wide, symmetry, plenum + gaskets + slot + baseplate + fins + canopy + TIM). Sponsor-aligned (guidance asks for ANSYS Export files).
- **Python** (numpy/scipy/matplotlib): `cfd/plate_model.py` (reduced-order full-plate model, calibrated to Icepak within ~1 K for the design; over-predicts the stagnant baseline HBM by ~7 K, so Table I uses Icepak only), `cfd/unitcell_march.py` (channel solver), `cfd/powermap.py` (xlsx parser).
- **CadQuery**: `cad/finplate_gen.py` (parametric generator + DfAM checker), `cad/design_canopy_A.json`, `cad/canopy_A.step` (212 MB; zipped 28.6 MB).
- **OpenFOAM 12 (blueCFD, native Windows)**: used early for unit cells; pressure drop is 2x theory (unexplained), so not used for numbers.
- Bugs fixed along the way: plate-model die-face node bias (~3 K), chip-bridging, Picard under-heating, hung Icepak sessions blocking the licence, run script not saving solved fields, archive export arguments.

## 6. Deliverables status
| Item | Status |
|---|---|
| Base + fin plate STEP | Done: `submission/CAD/canopy_A_step.zip` |
| Assembly | Done: `submission/CAD/Assembly_provided.stp` + README instructions (swap plate, same frame) |
| Simulation zip | Done: `submission/simulation_files.zip` (100 MB, 4 solved .aedtz, scripts, results.json, column CSV, figures) |
| White paper | Built: `paper/white_paper.docx` / `.pdf` (3 body pages + appendix, Word-rendered). Needs team names, affiliations, mentor, AI-use statement edits, then re-export PDF |
| Organizer email | Drafted: `organizer_email.md`. **Not sent.** Asks chip model (TIM-only vs 0.7 mm die), confirms flow direction, Student-licence files, where 4 psi is measured |
| Registration | Not done (link posted near the deadline) |

## 7. File map
- `cfd/RESULTS.md` - running log of all studies and results (most detailed history)
- `DESIGN_REVIEW_360.md` - physics ceiling and TRL/ARL/BRL/FRL review
- `NEXT_STEPS.md` - older handoff (partly superseded by this file)
- `baseline_fin_geometry.md` - geometry extraction notes
- `icepak/` - Icepak scripts (`slice_stack2.py`, `batch.py`, `rtd.py`, `export_archives.py`, `jobs_*.txt`) and results; `paper/` - paper builder (`build_paper.py`, `content.py`, `compute_results.py`, `fig_schematic.py`), figures, results.json
- `submission/` - everything for upload (see README.md there)

## 8. Open items / risks
1. **Send the organizer email** (add name/team). GPU is only ~2.2 K under the 100 C limit even in the TIM-only model; with the 0.7 mm die both baseline and design exceed it. Confirming the chip model is the biggest compliance question.
2. Edit the paper (names, affiliations, mentor, AI-use disclosure matching your real use) and re-export the PDF.
3. Register and upload by Jan 2 (deadline Jan 4): paper PDF, STEP zip, assembly, simulation zip.
4. Ask Fabric8Labs (DfAM review) whether process fluid clears from under roofed micro-channels; 0.1 mm slots are the same class of risk as the baseline's 0.1 mm gaps.
5. Known modelling limits: x-uniform column assumption (conservative, no lateral spreading to cooler neighbours), plenum maldistribution only hand-estimated (< 3%), manifold/fitting pressure drop estimated from loss coefficients (not CFD), copper k = 400 in Icepak vs ~380 printed (~0.5 K).
6. Possible extras: full-plate Icepak check with a full ANSYS licence (optional; competition offers licences).

## 9. Working constraints and preferences
- Do not send the user's email address to outside services. Downloads need explicit permission.
- AI-generated content must be disclosed in the paper's Acknowledgments.
- Student Ansys licence: mesh-size cap, 4 cores, one session (kill stray `ansysedtsv.exe` between runs).
- The user wanted the paper held until explicitly asked (it has now been built at their request).
