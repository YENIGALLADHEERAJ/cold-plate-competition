# Baseline fin plate geometry (from Baseline_Fin_Plate.stp)

Measured with cadquery; all values mm unless noted. Origin at baseplate centre, baseplate top at z = 2, fin tops at z = 4.

| Item | Value |
|---|---|
| Baseplate | 78 x 78 x 2 (x,y,z), centred on origin, z = 0..2 |
| Fin type | Straight, continuous plate fins, constant cross-section over full height |
| Fin count | 271 |
| Fin thickness | 0.100 (all identical) |
| Gap between fins | 0.100 (all identical) |
| Pitch | 0.200 |
| Fin height | 2.000 (z = 2..4) |
| Fin length | 52.150, running along Y |
| Fin array width | 54.100 along X, x = -27.075 .. 27.025 (0.025 off-centre) |
| Fin array y-extent | -26.075 .. 26.075 |
| Solid fraction in fin region | 50.1 % (1413.3 mm2 of 2821.4 mm2) |
| Fin aspect ratio | 20:1 (2.0 / 0.1) |
| Copper added by fins | 2826.5 mm3 |
| Wetted fin area (sides + tops) | ~57,900 mm2 |
| Hydraulic diameter of one gap | 2*w*h/(w+h) = 0.19 mm (0.1 x 2.0 channel) |

Other baseplate features: 36 cylindrical and 32 conical faces (holes at e.g. (+/-37.5, +/-37.5) and a column at x = -35.1) - outside the fin plate design space.

## Print-rule check (Guidance v4)
- Min feature 0.100: baseline sits exactly at the limit.
- 33 1/3 um grid: 0.100 = 3 pixels, 0.200 pitch = 6 pixels, aligned.
- Max positive XY feature 0.500: ok.
- Fin plate envelope 54.1 x 52.15 x 2: matches exactly.

## Assembly layout and flow path (from Assembly.stp + guidance page-1 figures)
Assembly axes: Y is vertical (stack height); fins run along Z, fin array spans X. Stack, bottom to top: PCB y 0..1.6, substrate 1.6..4.6, chips/TIM, fin plate 5.5..9.5, manifold 10.5..29.5 (flange 7.5..17.5).

Chip positions (plan view, x / z, mm). Chips sit in nested sub-assemblies whose transform is not fully applied in my extraction; the in-plane mapping below matches the TIM footprint (x +/-26.08, z +/-25.08) and the 26 x 30 / 12 x 10 chip sizes, so I trust it.
- GPU1: x -26.08..-0.07, z -15..15. GPU2: x 0.07..26.08, z -15..15.
- HBM1-4: z +15.07..25.08; x = -25.15..-13.15, -13..-1, 1..13, 13.15..25.15.
- HBM5-8: z -25.08..-15.07; same four x ranges.
So the GPUs occupy the centre band (|z| < 15) and the HBM stacks the two outer bands (15 < |z| < 25).

Manifold (inferred from slices; consistent with the cut-away figure in the guidance):
- Port A at x ~ 0, z = 0 (about 10 mm dia). Feeds a central slot over the fins: slot runs along X, ~3 mm wide (|z| < 1.5), the full 54 mm fin-array width. Water jets down onto the middle of the fins.
- Under the GPU band (1.5 < |z| < 15.1) the manifold has solid blocks and the silicone gaskets sit on the fin tops, so water must travel through the fins along Z.
- Over the HBM bands (15.1 < |z| < 26.1) the top is open into a plenum (x -40.1..27.1, z +/-26.1, y 17.5..20.5) that collects the water.
- Port B at x ~ -34.6, z = 0 (outside the fin array) drains the plenum.
- Flow direction is NOT settled (earlier version of this file assumed port A = inlet; see below). Confirm with the organizers (asmeheatsinkchallenge@gmail.com).
- CORRECTION (reasoned, not verified): with port A as inlet, the fins under the open HBM zones (|z| > 15.1) would sit between two ends both at plenum pressure, so almost no coolant would flow along them and the baseline HBM would starve. That looks unlike an intended baseline. The reverse direction (port B inlet -> plenum -> down into the HBM-zone fins -> along Z under the gaskets -> central slot -> port A outlet) gives the HBM fresh 45 C water and the GPU the warmed water. The GPU has far more temperature margin (100 C limit vs 70 C), so this is the more plausible design intent.
- The hand estimate (baseline_estimate.py) assumed port A = inlet and fully flowing HBM fins, so its HBM number (63 C) should not be trusted until the direction is known.
- The die adds a conduction step the hand estimate omitted: 0.7 mm silicon, about 3 K at 50 W/cm2 (HBM) and about 12 K at 200 W/cm2 (GPU peak cell), assuming heat is generated on the die face away from the cold plate.
- Fin flow length is about 24.6 mm per side (z = 1.5 to 26.075), two halves in parallel.

## Still to check
- Port A / port B inlet vs outlet assignment (above).
- Exact gasket and plenum sealing heights for the CFD domain.
