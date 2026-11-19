# Status (2026-11-18)
Design: baseline straight fins + slotted canopy (cad/design_canopy_A.json, cad/canopy_A.step, zipped cad/canopy_A_step.zip).
Flow direction confirmed (edge fitting = inlet). GPU compliant in the guidance (TIM-only) model; see cfd/RESULTS.md "2026-11-18 debug pass".

Pipeline for Table I / paper:
1. icepak: py batch.py jobs_final.txt   (62 Icepak column runs, ~2.5 h; skips finished ones)
2. paper:  py compute_results.py         -> results.json + fig/Tz.png, fig/columns.png, fig/speed.png
3. paper:  py fig_schematic.py ; py build_paper.py -> white_paper.docx (official template)

Team to do: names/affiliations in the paper header, edit the AI-use statement, send organizer_email.md,
export Icepak archives (.aedtz) for the simulation zip, register and upload by Jan 4, 2027 (target Jan 2).
