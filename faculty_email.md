To: [Faculty name / email]
Subject: Request for your review before submission: 2026-27 ASME K-16 / IEEE ITherm Cold Plate Competition (due Jan 4)

Dear Professor [Surname],

I am writing to ask for your feedback on our entry to the 2026-27 ASME K-16 / IEEE ITherm Cold Plate Student Design Competition before we submit. The white paper and design files are due on January 4, 2027, and we plan to submit by January 2, so feedback by [date, e.g. December 12] would let us act on it.

**The challenge.** Design an additively manufactured (Fabric8Labs, pure copper) fin plate for a liquid-cooled GPU/HBM test vehicle (1,493 W, 2.25 L/min water at 45 °C). Only the fin plate may change; the manifold, gasket, baseplate and TIM are fixed. The figure of merit rewards lower maximum GPU and HBM temperatures (weights 0.3 and 0.7), with a penalty above 4 psi and disqualification above 100 °C (GPU) or 70 °C (HBM).

**Our design.** The provided fins (0.1 mm fin, 0.1 mm gap, 2 mm tall) are already at the printable minimum feature size, so we kept them and added a thin slotted copper canopy across the fin tips over the two HBM bands. In the baseline, about 80% of the inflow enters within 2 mm of the gasket edge and the outer part of each HBM die sits in nearly stagnant water. The canopy spreads the inflow along the whole band, like a manifold-microchannel inlet. It is printable (self-supporting 45° underside, all features on the 33⅓ µm grid) and cannot be made by machining.

**Predicted result (Ansys Icepak, 26 power-map columns, baseline and design).**

| | T_GPU (°C) | T_HBM (°C) | ΔP (psi) |
|---|---|---|---|
| Baseline | 97.8 | 65.6 | 1.61 |
| Our design | 97.8 | 62.4 | 1.75 |

This gives FoM ≈ 0.106 (about 0.095–0.12 for a ±33 µm slot-width error). The pressure drop is far below the 4 psi threshold. We also tested many alternatives (offset-strip, split and thicker fins, flow redistribution, an outlet ridge, 19 canopy variants) and none beat this design within the print rules.

**Where we would most value your opinion.**
1. **Chip model.** The guidance specifies only a 0.2 mm TIM (k = 20 W/m·K), but the assembly CAD contains 0.7 mm chips. With heat applied at the TIM, our GPU peak is 97.8 °C (about 2 K under the limit). With a 0.7 mm silicon die heated at the active face, both the baseline and our design exceed 100 °C. We have written to the organizers to ask, and we would like your view on how to present this.
2. **Modelling validity.** We used steady laminar conjugate Icepak models of one power-map column at a time (Student licence mesh limits), assuming each column repeats across the plate, plus a reduced-order full-plate model for screening. Is this credible, and what extra check would reviewers expect?
3. **Pressure drop.** The manifold and fitting losses (about 6.9 kPa) are estimated from loss coefficients, not simulated.
4. **Novelty and the additive-manufacturing case.** Is the canopy creative enough for the "innovative use of AM" criterion, and is the argument clear?
5. **The paper.** Clarity, structure, and whether the figures and Table I are convincing.

**Attached:** white paper (PDF). The project files, including the Icepak archives, STEP file and scripts, are in a private repository; I can give you access if you would like to look at them.

AI use: we used Claude (Anthropic) extensively for code, analysis scripts and drafting, and we disclose this in the paper's Acknowledgments as the competition requires. [Edit to match your actual use.]

Thank you very much for your time. Any comments, even brief ones, would be very helpful.

Best regards,
[Your name]
[Team name, University, Department]
[Contact details]
