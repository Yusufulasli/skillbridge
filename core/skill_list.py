"""The shared skill list (19 skills), Week 5.

Source: Edip's Week 4 proposal (week4/Edip/Edip_Week4_Ciktilar.md, "GÖREV 2"), built from the firms' review
(Firm A, B, D), the firm form answers and the teacher answers. Loaded with `python manage.py load_skill_list`.

Seven skills already existed as sample skills with shorter names. OLD_NAMES maps them, so the loader renames
those records instead of making a copy (their links to listings and schools stay as they are).
"""

# (name_tr, name_en, category, source). The source goes into Skill.description, so the admin can see
# where each skill comes from.
SKILL_LIST = [
    ("Teknik resim okuma (görünüş, kesit, ölçü)", "Reading technical drawings",
     "technical_drawing", "Existing list, Firm B, firm form, teachers"),
    ("Teknik resimde tolerans okuma", "Reading tolerances on drawings",
     "technical_drawing", "Firm A"),
    ("Bilgisayarda 2D/3D çizim (CAD, ör. SolidWorks)", "2D/3D drawing on computer (CAD, e.g. SolidWorks)",
     "technical_drawing", "Firm form (cad), teachers"),
    ("Mekanik proje (montaj resmi) okuma ve yorumlama", "Reading mechanical project drawings",
     "technical_drawing", "Firm D"),
    ("Klasik (üniversal) torna kullanımı", "Using a manual lathe",
     "machining", "Firm form (torna), Firm B"),
    ("CNC tezgâh ayarı (iş parçası ve takım sıfırlama)", "CNC machine setup (work and tool zero)",
     "machining", "Existing list"),
    ("CNC torna kullanımı", "Operating a CNC lathe",
     "machining", "Firm A, Firm B, firm form"),
    ("CNC freze kullanımı", "Operating a CNC milling machine",
     "machining", "Firm A, Firm B"),
    ("G-kod okuma ve basit düzeltme yapma", "Reading G-code and making simple changes",
     "machining", "Existing list, Firm A"),
    ("CAM programında basit takım yolu hazırlama", "Making a simple toolpath in CAM software",
     "machining", "Firm form (cam), teachers"),
    ("Kumpas ve mikrometre ile ölçüm", "Measuring with caliper and micrometer",
     "measurement_quality", "Existing list"),
    ("Kalite kontrol: ölçüyü resimdeki toleransla karşılaştırma",
     "Quality check: comparing measurements to drawing tolerances",
     "measurement_quality", "Existing list, Firm A"),
    ("TIG kaynağı", "TIG welding",
     "welding", "Existing list, firm form"),
    ("Elektrik ölçü aletleri kullanımı (multimetre, pens ampermetre)",
     "Using electrical meters (multimeter, clamp meter)",
     "electrical", "Firm D, firm form"),
    ("Alçak gerilim elektrik projesi okuma", "Reading low voltage electrical drawings",
     "electrical", "Firm D"),
    ("Hidrolik ve pnömatik devre şeması okuma", "Reading hydraulic and pneumatic circuit diagrams",
     "automation", "Firm D, firm form"),
    ("Temel makine bakımı, onarımı ve ayarı (bakım talimatına göre)",
     "Basic machine maintenance, repair and adjustment (following a checklist)",
     "maintenance", "Teachers"),
    ("Temel malzeme bilgisi (yaygın malzemeleri tanıma)", "Basic material knowledge (knowing common materials)",
     "other", "Firm form"),
    ("İş güvenliği sertifikası", "Occupational safety certificate",
     "other", "Existing list"),
]

# Old English name of an existing (sample) skill -> its English name in SKILL_LIST.
OLD_NAMES = {
    "CNC machine setup": "CNC machine setup (work and tool zero)",
    "Reading G-code": "Reading G-code and making simple changes",
    "Measuring with caliper / micrometer": "Measuring with caliper and micrometer",
    "Quality control": "Quality check: comparing measurements to drawing tolerances",
    "Workplace safety certificate": "Occupational safety certificate",
}


def names_for(name_en):
    """All English names one skill may have in the database: the current one and its old ones."""
    new = OLD_NAMES.get(name_en, name_en)
    return [new] + [old for old, current in OLD_NAMES.items() if current == new]
