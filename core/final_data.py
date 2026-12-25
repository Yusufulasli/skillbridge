"""Real data for the final version (Week 7), loaded with `python manage.py load_final_data`.

SKILL_MAP: Edip's table of the 19 skills and the MEB framework curricula for Machine and Design Technology
and Metal Technology (Week 5 report, Appendix B): 11 yes, 6 partly, 2 no. Teachers have not reviewed it yet.

FIRM_LISTINGS: only firms that gave permission, under a label and never under their name (this file is public).
Only skills the firm named itself are listed. Working hours and experience level were not given, so they stay
empty and the site does not show them.
"""

CURRICULUM_NAME = "MEB çerçeve öğretim programı (Makine ve Metal alanları)"

YES, PARTLY, NO = "yes", "partly", "no"

# English name in skill_list.SKILL_LIST -> status, in the same order.
SKILL_MAP = {
    "Reading and interpreting technical drawings": PARTLY,
    "Reading geometric and dimensional tolerances (GD&T)": PARTLY,
    "Using basic measuring instruments (caliper, micrometer, dial indicator)": YES,
    "Operating conventional (universal) lathe machines": YES,
    "Operating conventional (universal) milling machines": YES,
    "CNC lathe operation and setup": YES,
    "CNC milling / machining center operation": YES,
    "Reading CNC G-code / M-code and basic programming": YES,
    "CAD design software (SolidWorks / AutoCAD)": YES,
    "CAM software and toolpath generation": PARTLY,
    "Shielded metal arc welding (SMAW / stick welding)": YES,
    "Gas metal arc welding (MIG / MAG)": YES,
    "TIG (argon) welding": PARTLY,
    "Sheet metal forming and press operation": PARTLY,
    "Machine maintenance, repair and adjustment": PARTLY,
    "Basic electrical knowledge and control circuits": NO,
    "Hydraulic and pneumatic (fluid power) systems": YES,
    "Basic PLC and industrial automation knowledge": NO,
    "Occupational health and safety (OHS) and workplace ergonomics": YES,
}

DRAWING = "Reading and interpreting technical drawings"
TOLERANCES = "Reading geometric and dimensional tolerances (GD&T)"
MEASURING = "Using basic measuring instruments (caliper, micrometer, dial indicator)"
LATHE = "Operating conventional (universal) lathe machines"
CNC_LATHE = "CNC lathe operation and setup"
CNC_MILL = "CNC milling / machining center operation"
G_CODE = "Reading CNC G-code / M-code and basic programming"
CAD = "CAD design software (SolidWorks / AutoCAD)"
CAM = "CAM software and toolpath generation"
ARC = "Shielded metal arc welding (SMAW / stick welding)"
MIG_MAG = "Gas metal arc welding (MIG / MAG)"
TIG = "TIG (argon) welding"
ELECTRICAL = "Basic electrical knowledge and control circuits"
FLUID = "Hydraulic and pneumatic (fluid power) systems"
AUTOMATION = "Basic PLC and industrial automation knowledge"
SAFETY = "Occupational health and safety (OHS) and workplace ergonomics"

# (label, sector, field of study, skills the firm named)
FIRM_LISTINGS = [
    ("Firma A", "machinery", "machining",
     [DRAWING, TOLERANCES, MEASURING, CNC_LATHE, CNC_MILL, G_CODE, SAFETY]),
    ("Firma B", "casting", "machining",
     [ELECTRICAL, LATHE, CNC_LATHE, CNC_MILL, CAD, CAM, ARC, MIG_MAG, TIG]),
    ("Firma D", "other", "automation",
     [DRAWING, ELECTRICAL, FLUID, AUTOMATION, ARC, MIG_MAG, TIG]),
    ("Firma E", "other", "other",
     [DRAWING, MEASURING, CNC_LATHE, CNC_MILL, SAFETY]),
]
