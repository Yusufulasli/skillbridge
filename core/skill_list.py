"""The shared skill list (19 skills): the final list the team approved in Week 5.

Source: Edip and Esranur's final list (SkillBridge_Week5_1_Final_19_Skills_List.docx, approved in the team
WhatsApp group; Week 5 report, Appendix B). It combines the firm answers (Firm A, B, D), the teacher survey,
the welding answers of Firm B and Firm D and İŞKUR data. Loaded with `python manage.py load_skill_list`.

The Turkish names are the same as in the Week 6 student and teacher surveys
(week6/Batuhan_Edip/*.gs). If the team changes a Turkish name, change it in both places.

Earlier lists used other names (the 7 sample skills and the Week 4 proposal). OLD_NAMES maps each old English
name to the skill that replaces it, so the loader renames those records instead of making copies. When two old
skills became one (for example the two electrical skills), the loader merges them: their links to listings,
schools and student profiles move to one record.
"""

# (name_tr, name_en, category, source). The source goes into Skill.description, so the admin can see
# where each skill comes from. Order and numbers as in the Week 5 report, Appendix B.
SKILL_LIST = [
    # Technical drawing and measuring
    ("Teknik resim okuma ve yorumlama (görünüş, kesit, ölçü, montaj resmi)",
     "Reading and interpreting technical drawings",
     "technical_drawing", "Teacher survey (named twice), Firm D (mechanical drawings)"),
    ("Teknik resimde geometrik ve boyutsal tolerans okuma",
     "Reading geometric and dimensional tolerances (GD&T)",
     "technical_drawing", "Firm A"),
    ("Temel ölçü aletlerini kullanma (kumpas, mikrometre, komparatör)",
     "Using basic measuring instruments (caliper, micrometer, dial indicator)",
     "measurement_quality", "Core industrial skill"),
    # Machining and CNC
    ("Klasik (üniversal) torna kullanımı",
     "Operating conventional (universal) lathe machines",
     "machining", "Core manufacturing skill"),
    ("Klasik (üniversal) freze kullanımı",
     "Operating conventional (universal) milling machines",
     "machining", "Core manufacturing skill"),
    ("CNC torna kullanımı ve ayarı",
     "CNC lathe operation and setup",
     "machining", "Firm A, teacher survey"),
    ("CNC freze / işleme merkezi kullanımı",
     "CNC milling / machining center operation",
     "machining", "Firm A, teacher survey"),
    ("CNC G-kod / M-kod okuma ve basit programlama",
     "Reading CNC G-code / M-code and basic programming",
     "machining", "Firm A"),
    # CAD and CAM
    ("Bilgisayarda çizim ve tasarım (CAD, ör. SolidWorks, AutoCAD)",
     "CAD design software (SolidWorks / AutoCAD)",
     "technical_drawing", "Teacher survey (SolidWorks)"),
    ("CAM programında takım yolu hazırlama",
     "CAM software and toolpath generation",
     "machining", "Teacher survey (CNC/CAM)"),
    # Welding and sheet metal
    ("Örtülü elektrot (elektrik ark) kaynağı",
     "Shielded metal arc welding (SMAW / stick welding)",
     "welding", "Firms B and D"),
    ("Gazaltı (MIG/MAG) kaynağı",
     "Gas metal arc welding (MIG / MAG)",
     "welding", "Firms B and D"),
    ("TIG (argon) kaynağı",
     "TIG (argon) welding",
     "welding", "Firms B and D"),
    ("Sac metal şekillendirme ve pres kullanımı",
     "Sheet metal forming and press operation",
     "welding", "İŞKUR data"),
    # Maintenance and automation
    ("Makine bakımı, onarımı ve ayarı",
     "Machine maintenance, repair and adjustment",
     "maintenance", "Teacher survey (critical gap)"),
    ("Temel elektrik bilgisi ve kumanda devreleri",
     "Basic electrical knowledge and control circuits",
     "electrical", "Firm D"),
    ("Hidrolik ve pnömatik sistemler",
     "Hydraulic and pneumatic (fluid power) systems",
     "automation", "Firm D"),
    ("Temel PLC ve endüstriyel otomasyon bilgisi",
     "Basic PLC and industrial automation knowledge",
     "automation", "Industrial automation demand"),
    # Safety
    ("İş sağlığı ve güvenliği (İSG) ve ergonomi",
     "Occupational health and safety (OHS) and workplace ergonomics",
     "other", "Teacher survey (ergonomics)"),
]

# Old English name (sample data or the Week 4 proposal) -> the English name in SKILL_LIST that replaces it.
# Several old names may point to one new skill: the loader then merges those records into one.
OLD_NAMES = {
    # The 7 sample skills (core/management/commands/load_sample_data.py)
    "Reading technical drawings": "Reading and interpreting technical drawings",
    "CNC machine setup": "CNC lathe operation and setup",
    "Reading G-code": "Reading CNC G-code / M-code and basic programming",
    "TIG welding": "TIG (argon) welding",
    "Measuring with caliper / micrometer": "Using basic measuring instruments (caliper, micrometer, dial indicator)",
    "Workplace safety certificate": "Occupational health and safety (OHS) and workplace ergonomics",
    # Quality control has no separate skill any more; it is closest to reading tolerances (Appendix A).
    "Quality control": "Reading geometric and dimensional tolerances (GD&T)",
    # The Week 4 proposal (loaded in Week 5 before the final list was approved)
    "Reading tolerances on drawings": "Reading geometric and dimensional tolerances (GD&T)",
    "2D/3D drawing on computer (CAD, e.g. SolidWorks)": "CAD design software (SolidWorks / AutoCAD)",
    "Reading mechanical project drawings": "Reading and interpreting technical drawings",
    "Using a manual lathe": "Operating conventional (universal) lathe machines",
    "CNC machine setup (work and tool zero)": "CNC lathe operation and setup",
    "Operating a CNC lathe": "CNC lathe operation and setup",
    "Operating a CNC milling machine": "CNC milling / machining center operation",
    "Reading G-code and making simple changes": "Reading CNC G-code / M-code and basic programming",
    "Making a simple toolpath in CAM software": "CAM software and toolpath generation",
    "Measuring with caliper and micrometer":
        "Using basic measuring instruments (caliper, micrometer, dial indicator)",
    "Quality check: comparing measurements to drawing tolerances":
        "Reading geometric and dimensional tolerances (GD&T)",
    "Using electrical meters (multimeter, clamp meter)": "Basic electrical knowledge and control circuits",
    "Reading low voltage electrical drawings": "Basic electrical knowledge and control circuits",
    "Reading hydraulic and pneumatic circuit diagrams": "Hydraulic and pneumatic (fluid power) systems",
    "Basic machine maintenance, repair and adjustment (following a checklist)":
        "Machine maintenance, repair and adjustment",
    "Occupational safety certificate": "Occupational health and safety (OHS) and workplace ergonomics",
    # "Basic material knowledge (knowing common materials)" is not in the final list and has no replacement.
    # The loader does not delete it; an admin decides that by hand.
}


def names_for(name_en):
    """All English names one skill may have in the database: the current one and its old ones."""
    new = OLD_NAMES.get(name_en, name_en)
    return [new] + [old for old, current in OLD_NAMES.items() if current == new]


_POSITION = {name_en: i for i, (_, name_en, _, _) in enumerate(SKILL_LIST)}


def in_list_order(skills):
    """Skills in the order of SKILL_LIST (grouped as in the approved list: drawing, machining, CAD/CAM,
    welding, maintenance and automation, safety). Skills that are not in the list come last, by name."""
    return sorted(skills, key=lambda skill: (_POSITION.get(skill.name_en, len(_POSITION)), skill.name_en))
