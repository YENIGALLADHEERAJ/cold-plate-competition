To: asmeheatsinkchallenge@gmail.com
Subject: 2026-27 Cold Plate Competition - questions on chip model and simulation files

Dear Organizing Team,

Our team is preparing a submission for the 2026-2027 ASME K-16 / IEEE ITherm Cold Plate Design Competition and would appreciate clarification on a few points:

1. Chip model. Assembly.stp contains 0.7 mm thick test chips under the 0.2 mm TIM, but the simulation inputs on page 1 only specify the TIM. How should the chips be modelled: (a) heat flux applied at the TIM surface, (b) a 0.7 mm silicon die with heat generated at the active (RTD) face, or (c) heat generated through the die volume? With (b), our simulation of the provided baseline fin plate already gives a GPU sensor maximum of about 101 C, above the 100 C limit, so we want to be sure we apply the limit the way you intend. If (b), what die thermal conductivity should be used?

1b. Flow direction (confirming our reading of page 1): the fitting offset toward the edge feeds the plenum above the HBM regions (inlet), and the central fitting drains the central slot (outlet). Is that correct?

2. Baseline values in Table I. Should the baseline T_GPU, T_HBM and pressure drop come from our own simulation of the provided baseline fin plate, or will reference values be provided?

3. Simulation software. Are files from Ansys Student (Icepak / Electronics Desktop) acceptable for the "final simulation files" upload, given its mesh-size limits? Is a multi-scale analysis (detailed sub-models plus a reduced full-plate model) acceptable if the full assembly exceeds the student license limits?

4. Pressure drop. Is the 4 psi threshold measured between the inlet and outlet hose fittings, or at the manifold ports?

Thank you for organizing the competition.

Best regards,
[Name], on behalf of team [Team name]
[University]
