"""Musab 2.0: read-only DOCX and optional assessment plan checks. Python 3."""
import argparse, json, re, unicodedata, zipfile
from decimal import Decimal
from collections import Counter
from xml.etree import ElementTree as ET

W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
def norm(s):
    s=unicodedata.normalize('NFKC',s)
    s=''.join(c for c in s if unicodedata.category(c)!='Mn' and c!='ـ')
    return ' '.join(re.findall(r'\w+',s.translate(str.maketrans('أإآى','اااي'))))

def inspect(path, size=14):
    with zipfile.ZipFile(path) as z:
        xml=ET.fromstring(z.read('word/document.xml'))
    paragraphs=[]
    sizes=Counter()
    for p in xml.iter(W+'p'):
        content=''
        for r in p.iter(W+'r'):
            t=''.join(n.text or '' for n in r.iter(W+'t'))
            content+=t
            if not t.strip(): continue
            n=r.find(W+'rPr/'+W+'szCs')
            if n is None: n=r.find(W+'rPr/'+W+'sz')
            sizes[float(n.get(W+'val'))/2 if n is not None else None]+=1
        if content.strip(): paragraphs.append(norm(content))
    issues=[]
    for sz,count in sizes.items():
        if sz!=size: issues.append(f'حجم خط مباشر {sz or "موروث يحتاج فحصاً"} في {count} مقطعاً. الهدف {size}')
    if not paragraphs: issues.append('تعذر استخراج نص الورقة')
    for i,p in enumerate(paragraphs):
        if not re.search(r'انسب|لمن|صاحب|مؤلف|اصحاب',p): continue
        hits=set()
        for j,q in enumerate(paragraphs):
            if i==j or not re.search(r'سمي|مجموعت|ديوان|قصيد|الشاعر|الف |نظم|تأليف|تاليف',q): continue
            words=p.split()
            for k in range(len(words)-1):
                phrase=' '.join(words[k:k+2])
                if set(phrase.split()) & set("اكتب ثم ثلاثة ثلاث ابيات مضبوطة بالشكل فقط اجب انسب مما الاتية ياتي قصيدة من الي في".split()): continue
                if len(phrase)>=7 and ' '+phrase+' ' in ' '+q+' ' and (phrase,j) not in hits:
                    issues.append(f'راجع احتمال كشف جواب «{phrase}» في الفقرتين النصيتين {i+1} و{j+1}')
                    hits.add((phrase,j))
    return issues

def plan(data):
    out=[]
    def number(v):
        n=Decimal(str(v))
        if not n.is_finite() or n<=0: raise ValueError('درجة غير موجبة أو غير صالحة')
        return n
    total=number(data['total'])
    rows=data['items']
    if not rows or not data['paths']: raise ValueError('المطالب أو المسارات مفقودة')
    for key,row in rows.items():
        number(row['marks'])
        for field in ('answer','source','lesson','level','difficulty'):
            if not str(row.get(field) or '').strip(): out.append(f'{key} حقل ناقص {field}')
        for other,r in rows.items():
            a=norm(row.get('answer') or '')
            if key!=other and len(a)>=4 and ' '+a+' ' in ' '+norm(r['prompt'])+' ':
                out.append(f'جواب {key} مذكور في نص {other}، تحقّق من استقلالهما')
    used=set()
    for name,ids in data['paths'].items():
        if not ids or len(ids)!=len(set(ids)): out.append(f'{name} مسار فارغ أو مطلب مكرر')
        used.update(ids)
        sources=Counter()
        for k in ids: sources[rows[k].get('source') or '?']+=number(rows[k]['marks'])
        score=sum(sources.values())
        if score!=total: out.append(f'{name} المجموع {score} والمطلوب {total}')
        for src,val in sources.items():
            if val>total/2: out.append(f'{name} راجع تركّز {val} درجة من {src}')
    if set(rows)-used: out.append('مطالب خارج جميع المسارات '+str(sorted(set(rows)-used)))
    return out

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--docx')
    ap.add_argument('--size',type=float,default=14)
    ap.add_argument('--plan')
    args=ap.parse_args()
    if not (args.docx or args.plan): ap.error('حدد --docx أو --plan')
    issues=inspect(args.docx,args.size) if args.docx else []
    if args.plan:
        with open(args.plan,encoding='utf-8-sig') as f: issues+=plan(json.load(f))
    print(*issues,sep='\n')
    print('يلزم التحقق البشري من المعنى والطبعة والتنسيق النهائي.')
    raise SystemExit(1 if issues else 0)
