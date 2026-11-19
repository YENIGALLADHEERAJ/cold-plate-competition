# Submission package: slotted-canopy fin plate (canopy_A)

2026-2027 ASME K-16 / IEEE ITherm Cold Plate Student Design Competition.
White paper: `white_paper.pdf` (draft; team names, affiliations, mentor and the AI-use statement still to be filled in `white_paper.docx`).

## CAD
| File | What it is |
|---|---|
| `CAD/canopy_A_step.zip` | **Base + fin plate part** (`canopy_A.step`, 212 MB unzipped). One valid solid, 14,800.6 mm³, bbox x/y ±39 mm, z 0-4 mm. |
| `CAD/Assembly_provided.stp` | The organizers' test assembly, unchanged. |

**Assembly set:** `canopy_A.step` uses exactly the coordinate frame of the provided `Baseline_Fin_Plate.stp`. A boolean check showed our regenerated baseline differs from the provided file by 0.0000 mm³ in both directions, and canopy_A is that plate plus a 55.4 mm³ canopy. To build the test assembly, replace the FIN_PLATE part in `Assembly_provided.stp` with `canopy_A.step` at the same placement.

Design: the provided straight fins (271 fins, 0.1 mm thick, 0.1 mm gaps, 2 mm tall) plus a slotted copper canopy across the fin tips over both HBM bands (15.1 ≤ |z| ≤ 25.0 mm): strips 0.4667 mm (14 px) and slots 0.1 mm (3 px), 18 strips per band, 0.1 mm thick at the gap centre with a self-supporting 45° V underside. Every feature lies on the 33⅓ µm grid. The automatic DfAM checks pass: minimum feature 0.1 mm, maximum positive XY feature 0.467 mm ≤ 0.5 mm, overhang 45° ≥ 20°.

## Simulation
- `simulation/*.aedtz`: Ansys Icepak 2025 R2 (Student) project archives, solved and exported with results (Archive Project) so they open on another computer:
  - `st2_x7.07_none_d0` and `st2_x7.07_0.46667-0.1-15.1-25.0_d0`: baseline and design at the limiting power column (x = 7.07 mm), which sets T_GPU and T_HBM in Table I.
  - `st2_x-3.75_*`: the same pair at a GPU-centre column.
- `simulation/results/`: `results.json` (Table I values, sensitivity, mesh study), `column_results.csv` (all 26 columns × 2 designs) and figures.
- `simulation/scripts/`: the full pipeline. `slice_stack2.py` builds and solves one column slice, `batch.py` runs all columns, `rtd.py` gives the 2 × 2 mm RTD-cell maxima, `compute_results.py` builds Table I, `plate_model.py` is the reduced-order full-plate model, and `finplate_gen.py` with `design_canopy_A.json` is the CAD generator and DfAM checker. Paths in the scripts are absolute (the project folder); edit `HERE` to rerun them elsewhere.

### Model summary
Laminar, steady, conjugate Icepak models of a column slice: half a fin pitch wide (0.1 mm, symmetry both sides) and running the full length of the plate, with the plenum, gaskets, outlet slot, 2 mm Cu baseplate, fins, canopy and 0.2 mm TIM (k = 20 W/m·K). Each 2 mm power-map row is applied as a heat flux at the TIM (guidance inputs). All 26 power-map columns were run for both designs. Water properties at 50 °C, 2.25 L/min, 45 °C inlet. Sensor temperature = mean over each 2 × 2 mm RTD cell.

### Results (worst sensor over the plate)
| | T_GPU (°C) | T_HBM (°C) | ΔP (psi) |
|---|---|---|---|
| Baseline (provided fin plate) | 97.84 | 65.56 | 1.61 |
| canopy_A | 97.76 | 62.45 | 1.75 |
| **FoM** | | | **0.106** |

ΔP = Icepak slice (plenum to outlet slot) + manifold and two barbed fittings from loss coefficients (6.87 kPa).
Mesh study (axial cell 0.3 → 0.15 mm): the HBM gain changes by 0.09 K.
Flow uniformity: a 1-D dividing-manifold model of the real plenum (geometry extracted from the assembly) gives < 1% column-to-column flow spread (manifold/plenum_1d.py).
Canopy V underside: modelled as extra blockage, T_HBM changes by 0.01 K (flat-roof model adequate).
Print tolerance (slot width ±1 pixel = ±33 µm at the limiting column): T_HBM 62.07 °C (0.067 mm slots) / 62.72 °C (0.133 mm slots) vs 62.45 °C nominal, so FoM stays within about 0.095-0.12.
Sensitivity, 0.7 mm Si die from the CAD with heat at the active face: baseline 106.6 / 69.0 °C, design 106.5 / 65.4 °C. Both exceed the GPU limit in that chip model; the design never raises T_GPU.

AI use: Claude (Anthropic) wrote and ran the analysis, Icepak automation and CAD scripts in this package.
