"""White paper text. Values are pulled from results.json (r). Markup: _{sub} ^{sup} *it* **bold**."""
def fmt(v, n=1): return ("%%.%df" % n) % v

def abstract(r):
    b, d = r["baseline"], r["design"]
    return ("Abstract—We keep the provided 0.1 mm fin / 0.1 mm gap plate, which is already at the printable minimum feature size, "
            "and add a 0.1 mm thick copper canopy with 0.1 mm slots printed across the fin tips over both HBM bands. Simulation of the baseline shows "
            "that coolant from the inlet plenum enters the fins almost entirely within 2 mm of the gasket edge, leaving the channels over most of the "
            "HBM dies nearly stagnant. The canopy adds a distributed entry resistance that spreads the inflow along the whole HBM band, turning it "
            "into a manifold-microchannel-like inlet. Conjugate CFD (Ansys Icepak) of all 26 power-map columns, cross-checked by a reduced-order "
            "full-plate model, predicts that the maximum HBM temperature falls from %s to %s °C with the GPU unchanged (%s vs %s °C) at a pressure "
            "drop of %s psi, giving FoM = %s. Every feature lies on the 33⅓ µm print grid and meets the 0.1–0.5 mm feature and 20° overhang rules; "
            "the canopy underside is a self-supporting 45° V that could not be made by machining or skiving."
            % (fmt(b["T_HBM"]), fmt(d["T_HBM"]), fmt(d["T_GPU"]), fmt(b["T_GPU"]), fmt(d["dp_psi"], 2), fmt(r["FoM"], 3)))

def table_values(r):
    b, d = r["baseline"], r["design"]
    return [("Baseline Max GPU", fmt(b["T_GPU"])), ("Baseline Max HBM", fmt(b["T_HBM"])), ("Baseline Pressure Drop", fmt(b["dp_psi"], 2)),
            ("Max GPU Temperature", fmt(d["T_GPU"])), ("Max HBM Temperature", fmt(d["T_HBM"])), ("Pressure Drop,", fmt(d["dp_psi"], 2)),
            ("Figure of Merit", fmt(r["FoM"], 3))]

def content(r, tbl, fom_def):
    b, d = r["baseline"], r["design"]; s7 = r.get("die07", {}); ms = r.get("mesh", {})
    dTh = b["T_HBM"] - d["T_HBM"]
    sens = ""
    if "baseline" in s7 and "design" in s7:
        sens = (" The assembly CAD also contains 0.7 mm thick test chips. If they are modelled as silicon (k = 120 W/m·K, between the 300 K and 400 K values of [5]) with the heat "
                "generated at the active face, both plates run hotter: T_{GPU} = %s °C (baseline) and %s °C (design), and T_{HBM} = %s and %s °C. The GPU "
                "limit is then set by the chip stack, not by the cold plate: the design never raises T_{GPU} above the baseline. We used the TIM-only model "
                "for Table I because it uses only the simulation inputs listed in the guidance, and we have asked the organizers to confirm the chip model."
                % (fmt(s7["baseline"]["T_GPU"]), fmt(s7["design"]["T_GPU"]), fmt(s7["baseline"]["T_HBM"]), fmt(s7["design"]["T_HBM"])))
    mesh = ""
    if isinstance(ms.get("design"), dict) and isinstance(ms.get("baseline"), dict):
        mb, md = ms["baseline"], ms["design"]
        mesh = (" Halving the axial cell size (0.3 to 0.15 mm) changes the HBM gain by %s K and T_{GPU} by less than %s K."
                % (fmt(abs((mb["fine"][1] - md["fine"][1]) - (mb["coarse"][1] - md["coarse"][1])), 2),
                   fmt(max(abs(mb["fine"][0] - mb["coarse"][0]), abs(md["fine"][0] - md["coarse"][0])) + 0.005, 2)))
    return [
        ("Heading1", "Design Description"),
        ("BodyText", "The manifold feeds water at 2.25 L/min and 45 °C from the side fitting into a 3 mm plenum above the two HBM bands (15.1 < |z| < 26.1 mm). "
         "The water drops into the fin channels there, runs along the fins under the two gaskets (1.5 < |z| < 15.1 mm, over the GPUs) and leaves through "
         "the central slot (|z| < 1.5 mm) to the central fitting (Fig. 1). The baseline plate has 271 straight fins, 0.1 mm thick and 2 mm tall, with "
         "0.1 mm gaps (hydraulic diameter 0.19 mm, Re ≈ 120). Its fin and gap widths are already at the 0.1 mm minimum feature size, so a finer "
         "pitch is not available, and the 2 mm height is fixed by the design space."),
        ("BodyText", "Our simulations of the baseline showed where the remaining margin is. Over the open HBM bands, the fin tops are a nearly equal-pressure "
         "inlet, so the water takes the shortest path: about 80% of it enters within 2 mm of the gasket edge, and the channel velocity over the outer "
         "60% of each HBM die drops below 0.03 m/s (Fig. 3). Those dies are cooled by almost stagnant water."),
        ("BodyText", "**Slotted inflow canopy.** We print a thin copper canopy across the fin tips over each HBM band (15.1 ≤ |z| ≤ 25.0 mm). It consists of "
         "strips 0.467 mm wide (14 pixels) separated by 0.1 mm slots (3 pixels), 18 strips per band. Each strip is 0.1 mm thick over a gap centre and "
         "its underside is an inverted 45° V over every gap, so it is self-supporting. The slots add an entry pressure drop that is large compared with "
         "the axial pressure change along the open band, so every slot row draws a similar flow. The coolant now enters along the whole HBM band as "
         "short jets into the 0.1 mm channels, like a manifold microchannel [2], [3], and the channel velocity over the HBM dies rises to 0.1–0.5 m/s. The "
         "last 1 mm (25–26.1 mm), outside the dies, stays open. The GPU zone keeps the baseline fins, which are already at the minimum pitch."),
        ("fig", "fig/schematic.png", "Flow path through the manifold and fin plate (section along the fins; not to scale vertically). The slotted canopy covers the fin tops over the HBM bands."),
        ("Heading1", "Design Analysis"),
        ("BodyText", "**Models.** We used three levels of model. (i) A conjugate channel model (marching solver, checked against Icepak) gave "
         "the fin heat-transfer coefficient and friction factor; for a single straight channel Icepak gave 5.90 kPa against 5.6–5.8 kPa from fully "
         "developed laminar theory [4], and wall temperatures within 0.05 K of the marching solver. (ii) Ansys Icepak 2025 R2 (laminar, steady, "
         "conjugate) models of a *column slice*: half a fin pitch wide (0.1 mm, symmetry on both sides) and running the full length of the plate, "
         "including the plenum, the gasket blocks, the central slot, the 2 mm baseplate, the 2 mm fins, the canopy and the 0.2 mm TIM (k = 20 W/m·K). "
         "Each 2 mm row of the power map is applied as a heat flux at the TIM, and each run takes the powers of one 2 mm power-map column. We ran all "
         "26 columns for both designs, each within the student licence mesh limit. (iii) A reduced-order full-plate model (1-D hydraulic "
         "network per channel, coupled coolant energy balance and 3-D conduction through the chip stack and baseplate) captured lateral spreading "
         "and screened design variants. It agrees with Icepak within 1 K for the GPU and for the canopy design, but over-predicts the stagnant baseline HBM "
         "region by about 7 K, so Table I uses Icepak only."),
        ("BodyText", "**Assumptions.** Water properties at 50 °C; copper k = 400 W/m·K (Icepak library; using the 380 W/m·K quoted for printed copper "
         "raises the GPU peak by about 0.5 K and does not change the FoM). Laminar flow (Re ≤ 150 in the fins). The 1.5 µm roughness is under "
         "1% of the channel hydraulic diameter, so we neglected it. Each column slice treats its power column as repeating across x, which removes "
         "lateral spreading to cooler neighbours and is therefore slightly conservative. Uniform flow across the 54 mm fin array: a 1-D dividing-manifold "
         "model of the real inlet plenum (3 mm × 52 mm, extracted from the assembly CAD) gives a column-to-column flow spread below 1%, worth about 0.1 K. "
         "Modelling the canopy's 45° V underside as extra blockage changes T_{HBM} by 0.01 K, so the flat-roof canopy model is adequate. The sensor temperature is the mean chip-face temperature over each 2 × 2 mm RTD cell, and "
         "T_{GPU} and T_{HBM} are the maxima over all cells, as in the guidance [1]." + mesh),
        ("BodyText", "**Pressure drop.** The slice models give the pressure drop from the plenum to the outlet slot (fins, canopy and slot). We added the "
         "manifold and fittings from loss coefficients [6]. The two 90° barbed fittings (5.59 mm bore, 1.53 m/s) have K ≈ 2.9 each, and the ports and "
         "plenum turns add about 0.2 kPa: %s kPa in total. Together with the fins this gives ΔP = P_{inlet} − P_{outlet} = %s psi (baseline) and %s psi (design), "
         "well below the 4 psi penalty threshold." % (fmt(r["dp_manifold_Pa"] / 1e3), fmt(b["dp_psi"], 2), fmt(d["dp_psi"], 2))),
        ("BodyText", "**Results.** The canopy lowers the hottest HBM sensor by %s K and leaves the GPU unchanged (Fig. 2, Fig. 4). Both maxima sit in "
         "the 83 W GPU columns (x = ±7–9 mm). The GPU peak is the 8 W row on the outlet line, where the coolant has collected the heat of the whole "
         "column; the canopy does not change the flow there. The HBM peak is the first HBM row, which receives heat from the adjacent 8 W GPU edge "
         "cells through the baseplate. That is why the gain there is smaller than the 4.7 K the canopy gives in columns without GPU edge heating. "
         "We tested 19 canopy variants in Icepak (strip width 0.23–0.5 mm, slot width 0.1–0.2 mm, band length, graded layouts, open gaps at the "
         "gasket edge). The gain grows as the canopy closes and levels off at about 0.47 mm strips with 0.1 mm slots, the most closed layout the "
         "print rules allow. A ±1-pixel (±33 µm) slot-width error changes T_{HBM} by −0.38/+0.27 K, so the FoM stays between about 0.095 and 0.12. "
         "We also bounded the problem. Even perfect convection would lower T_{HBM} at the limiting column by only about 5 K, because the TIM, the "
         "baseplate and the GPU-to-HBM spreading are fixed. The 0.1 × 2 mm fins are conduction-limited (fin efficiency about 0.42), and thicker, "
         "root-thickened or split fins lose 5–26%% of conductance. Rejected concepts: offset-strip fins (no gain), flow redistribution toward the "
         "hot columns (ΔFoM ≤ +0.007) and a copper flow-splitter ridge at the outlet line (+0.2 K on the GPU)." % fmt(dTh) + sens),
        ("fig", "fig/Tz.png", "Chip-face temperature along the flow direction for the hottest GPU power column (Icepak column slice)."),
        ("fig", "fig/speed.png", "Axial channel velocity at mid fin height. Without the canopy, the channels over the outer HBM die are nearly stagnant."),
        ("Heading2", "Predicted Figure of Merit"),
        ("raw", tbl),
        ("BodyText", "Table I gives the modelled maxima over all 26 columns. The baseline values come from our own simulation of the provided fin plate "
         "with the same models. Both maxima occur in the mirror-symmetric columns x = ±7–9 mm. With these values, "
         "FoM = 0.3(%s − %s)/(%s − 45) + 0.7(%s − %s)/(%s − 45) − 0 = %s. The pressure drop is below 4 psi, so there is no penalty."
         % (fmt(b["T_GPU"], 2), fmt(d["T_GPU"], 2), fmt(b["T_GPU"], 2), fmt(b["T_HBM"], 2), fmt(d["T_HBM"], 2), fmt(b["T_HBM"], 2), fmt(r["FoM"], 3))),
        ("raw", fom_def),
        ("fig", "fig/columns.png", "Maximum GPU and HBM sensor temperature for every power-map column (Icepak)."),
        ("Heading1", "Additive Manufacturing Analysis"),
        ("BodyText", "The canopy is a closed, slotted roof 0.1 mm thick bridging 0.1 mm gaps on top of 2 mm tall, 0.1 mm thick fins. Skiving, machining or "
         "brazing cannot make it, because there is no access to bond or cut a roof over 271 open micro-channels without filling them. Electrochemical "
         "AM builds it layer by layer: the 45° V underside of each strip rises from the fin edges, 0.05 mm over half a gap, so the roof is "
         "self-supporting (≥ 20° overhang rule) and needs no supports or post-processing inside the channels."),
        ("fig", "fig/canopy_cad.png", "Canopy geometry from our CAD generator. (a) A patch of the fin plate with the slotted canopy (the full plate has 271 fins and 18 strips per HBM band). (b) Section through one strip: the 45° V underside makes the 0.1 mm roof self-supporting over every 0.1 mm gap."),
        ("BodyText", "We sized every feature for the 33⅓ µm XY voxel grid: fin and gap 0.1 mm (3 px), pitch 0.2 mm (6 px), strip 0.467 mm (14 px), slot "
         "0.1 mm (3 px), strip pitch 0.567 mm (17 px). The canopy edge (15.1 mm) and the band end (25.0 mm) are also on the grid. Our parametric "
         "generator (CadQuery) builds the plate from a JSON description and checks it automatically. It checks grid alignment, minimum positive and "
         "negative feature (0.1 mm), maximum positive XY feature (0.467 mm ≤ 0.5 mm), overhang angle (45° ≥ 20°), Z thickness (canopy 0.1–0.15 mm ≥ 0.1 mm; layers ≥ 30 µm) and the 54.1 × 52.15 × 2 mm design space. We re-imported the exported STEP as a check: it is one valid solid of "
         "14,800.6 mm³ on the unmodified 78 × 78 × 2 mm baseplate. Because the design keeps the baseline fin field, it carries the same print risk as the baseline, with only the "
         "canopy added."),
        ("Heading1", "Acknowledgment"),
        ("BodyText", "[Mentor acknowledgment, if any.] **Use of AI-generated content:** in line with the IEEE policy on AI-generated content, the team "
         "used Claude (Anthropic), an AI assistant, extensively in this project. It wrote and ran the Python analysis code (reduced-order plate model, "
         "unit-cell solver, power-map parsing), the Icepak automation scripts (PyAEDT), the CadQuery CAD generator and DfAM checker, and the plotting "
         "scripts that produced Figs. 1–5. It also drafted the text of every section of this paper. The team set the objectives, reviewed the "
         "analyses and results, and edited and approved the final text. [Team: edit this statement so it matches your actual use.]"),
        ("Heading1", "References"),
        ("references", "ASME K-16 / IEEE ITherm, “2026–2027 Student Cold Plate Design Competition: guidance,” version 10/24/2026, revised Nov. 19, 2026."),
        ("references", "D. B. Tuckerman and R. F. W. Pease, “High-performance heat sinking for VLSI,” *IEEE Electron Device Lett.*, vol. EDL-2, no. 5, pp. 126–129, 1981."),
        ("references", "G. M. Harpole and J. E. Eninger, “Micro-channel heat exchanger optimization,” in *Proc. 7th IEEE SEMI-THERM Symp.*, 1991, pp. 59–63."),
        ("references", "R. K. Shah and A. L. London, *Laminar Flow Forced Convection in Ducts*. New York: Academic Press, 1978."),
        ("references", "C. J. Glassbrenner and G. A. Slack, “Thermal conductivity of silicon and germanium from 3 K to the melting point,” *Phys. Rev.*, vol. 134, no. 4A, pp. A1058–A1069, 1964."),
        ("references", "I. E. Idelchik, *Handbook of Hydraulic Resistance*, 3rd ed. New York: Begell House, 1996."),
    ]

def appendix(r):
    b, d = r["baseline"], r["design"]
    rows = []
    for (x, g0, h0, p0), (_, g1, h1, p1) in zip(r["columns"]["baseline"], r["columns"]["design"]):
        rows.append("x = %6.2f mm: GPU %s → %s °C, HBM %s → %s °C" % (x, fmt(g0), fmt(g1), fmt(h0) if h0 > 0 else "–", fmt(h1) if h1 > 0 else "–"))
    return [("BodyText", "**A. Column results (baseline → design, Icepak, TIM-only model).**")] + [("BodyText", t) for t in rows] + [
        ("BodyText", "**B. Files.** Simulation archive: Icepak project archives (.aedtz) of the baseline and design column slices for the hottest GPU "
         "and HBM columns, the batch scripts (slice_stack2.py, batch.py), the reduced-order model (plate_model.py) and the CAD generator "
         "(finplate_gen.py, design_canopy_A.json).")]
