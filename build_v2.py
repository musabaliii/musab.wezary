"""Build the full musab.wezary v2 ZIP offline from this repository."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
base = Path(__file__).resolve().parent
prefix = 'musab-wezary/'
with ZipFile(base / 'Musab_Wezary_Full.zip') as old:
    files = {k:old.read(k) for k in old.namelist()}
assert len(files)==39
text = (base/'SKILL.md').read_text(encoding='utf-8')
intro = text.split('## بنك الأسئلة المدمج')[0]
original = files[prefix+'SKILL.md'].decode()
assert 'الإصدار ٢' in intro and '## بنك الأسئلة المدمج' in text
guide = """## الفحص المساعد
شغّل من مجلد المهارة python3 scripts/audit.py --docx student.docx لفحص ملف الأسئلة. لتدقيق الدرجات انسخ references/plan.json واملأه ببيانات المطالب والمسارات المحتسبة ثم شغّل python3 scripts/audit.py --plan myplan.json. حدّد في source معرّفاً واحداً لورقة المصدر. الفحص مبدئي ولا يغني عن المراجعة اليدوية.

"""
files[prefix+'SKILL.md']=(intro+guide+original[original.index('## بنك الأسئلة المدمج'):]).encode()
files[prefix+'scripts/audit.py']=(base/'audit.py').read_bytes()
files[prefix+'references/plan.json']=(base/'plan.json').read_bytes()
files['README.md']+=('\n'+guide).encode()
out=base/'Musab_Wezary_v2.zip'
with ZipFile(out,'x',ZIP_DEFLATED) as z:
    for name,content in files.items(): z.writestr(name,content)
with ZipFile(out) as z:
    assert len(z.namelist())==41 and z.testzip() is None
print(out)
