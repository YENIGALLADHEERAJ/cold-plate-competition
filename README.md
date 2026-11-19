# Cold plate competition: slotted-canopy fin plate

Entry for the **2026-27 ASME K-16 / IEEE ITherm Cold Plate Student Design Competition**: an additively manufactured (Fabric8Labs, pure copper) fin plate for a liquid-cooled GPU/HBM test vehicle. Submission deadline: Jan 4, 2027, 11:59 pm ET.

## The challenge
Only the fin plate may change (54.1 × 52.15 × 2 mm on the fixed 78 × 78 × 2 mm baseplate); manifold, gasket, baseplate and TIM are fixed. Water at 2.25 L/min and 45 °C cools 1,493 W (GPU hot cells 200 W/cm²). Score:

FoM = 0.3·(T_GPU,base − T_GPU)/(T_GPU,base − T_in) + 0.7·(T_HBM,base − T_HBM)/(T_HBM,base − T_in) − 0.1·max(ΔP − 4 psi, 0)

Disqualified if T_GPU > 100 °C or T_HBM > 70 °C. Print rules: 33⅓ µm XY grid, 0.1 mm minimum feature, 0.5 mm maximum positive XY feature, ≥ 30 µm layers, ≥ 20° overhang.

## The design: `canopy_A`
The provided straight fins (0.1 mm fin / 0.1 mm gap / 2 mm tall) are already at the minimum printable feature size, so they are kept. In the baseline, about 80% of the inflow enters within 2 mm of the gasket edge and the outer part of each HBM die sits in nearly stagnant water. We add a thin **slotted copper canopy** over the fin tips in both HBM bands (15.1 ≤ |z| ≤ 25.0 mm): 0.4667 mm strips with 0.1 mm slots, 0.1 mm thick with a self-supporting 45° V underside. It spreads the inflow along the whole band like a manifold-microchannel inlet. The plate is the provided baseline plus 55.4 mm³, in the same coordinate frame.

## Predicted results
Ansys Icepak (2025 R2 Student), 26 power-map columns × 2 designs, heat applied at the TIM, worst 2 × 2 mm RTD cell:

| | T_GPU (°C) | T_HBM (°C) | ΔP (psi) |
|---|---|---|---|
| Baseline | 97.8 | 65.6 | 1.61 |
| canopy_A | 97.8 | 62.4 | 1.75 |

**FoM ≈ 0.106** (about 0.095–0.12 for a ±33 µm slot-width error). Caveats:
- The Icepak models are one-column slices (half a fin pitch wide, full plate length), not a single full-plate model, because of the Student licence mesh cap.
- ΔP is the Icepak plenum-to-outlet drop plus an estimated 6.9 kPa for the manifold and fittings (loss coefficients, not simulated).
- The assembly CAD has 0.7 mm chips that the guidance does not mention. With a 0.7 mm Si die heated at the active face, baseline and design both exceed 100 °C at the GPU (106.6 / 106.5 °C); the design never raises T_GPU. This is an open question for the organizers.

## Repository layout
| Path | Contents |
|---|---|
| `paper/` | White paper (`white_paper.docx` / `.pdf`), builder scripts, figures, `results.json` |
| `submission/` | Upload package: zipped STEP, provided assembly, 4 solved Icepak archives (`.aedtz`), scripts, results CSV; its own README describes it |
| `icepak/` | Icepak automation (`slice_stack2.py`, `batch.py`, `rtd.py`, `export_archives.py`), job lists and per-run result files |
| `cfd/` | Reduced-order plate model, unit-cell solver, power-map parser, study scripts; `RESULTS.md` is the full running log |
| `cad/` | Parametric fin-plate generator and print-rule checker (`finplate_gen.py`), design JSON, zipped STEP |
| `context.md` | Full project summary |
| `DESIGN_REVIEW_360.md` | Physics ceiling and readiness review (why nothing else beat the canopy) |
| `organizer_email.md`, `faculty_email.md` | Drafts of the emails to the organizers and to faculty |
| root files | Provided competition files (guidance PDF, STEP files, power-map xlsx, paper template) |

## Reproducing
Requires Python 3.11 with numpy, scipy, matplotlib, CadQuery; Ansys Electronics Desktop Student 2025 R2 with PyAEDT for the Icepak runs. Scripts use absolute paths (`D:\Cold Plate Competition\...`); edit the `HERE` constants to relocate.
```
cd cad && py finplate_gen.py design_canopy_A.json          # build + check the CAD
cd icepak && py batch.py jobs_final.txt                    # 26 columns x 2 designs (~2 h)
cd paper && py compute_results.py && py build_paper.py     # Table I, figures, paper
```
Not tracked (too large or regenerable): `cad/canopy_A.step` (212 MB; a zipped copy is in `cad/` and `submission/CAD/`), Icepak project folders and logs, OpenFOAM case folders, and the 100 MB `simulation_files.zip` (rebuild by zipping `submission/simulation/`).

## Status
Design, simulations, paper draft and submission package are complete. Remaining: team names and the AI-use statement in the paper, organizer reply on the chip model, faculty review, registration and upload.

## AI use
Claude (Anthropic) was used extensively for the analysis and CAD scripts, Icepak automation and drafting. This is disclosed in the paper's Acknowledgments, as the competition requires.
