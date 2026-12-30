"""Compare two editable presentations in slide order. Review flags are not semantic judgments."""
import re,sys,posixpath as pp
from zipfile import ZipFile
from xml.etree import ElementTree as ET
from itertools import zip_longest
from collections import Counter
R='{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
def content(path):
 with ZipFile(path) as z:
  rel={e.get('Id'):e.get('Target') for e in ET.fromstring(z.read('ppt/_rels/presentation.xml.rels'))}
  for s in ET.fromstring(z.read('ppt/presentation.xml')).findall('.//{*}sldId'):
   part=pp.normpath(pp.join('ppt',rel[s.get(R+'id')])).lstrip('/')
   root=ET.fromstring(z.read(part))
   title='';body=[]
   for o in root.find('.//{*}spTree'):
    h=o.find('.//{*}cNvPr')
    if h is None:continue
    n=h.get('name','')
    if n.startswith('탭 ') or n in ('페이지 번호','바닥글','제목 머리글','문서 머리글','연도','대각선 화살표'):continue
    txt=' '.join(''.join(t.text or '' for t in p.findall('.//{*}t')) for p in o.findall('.//{*}p'))
    if n=='Title':title=txt
    if txt.strip():body.append(txt.strip())
   text=' '.join(body)
   vals=Counter(re.findall(r'\d[\d,]*(?:\.\d+)?(?:~\d+)?(?:%p?|억원|만원|개월|대|개|종|건|곳|명|시간|분)',re.sub(r'\s+','',text)))
   yield title,text,vals,len(root.findall('.//{*}tbl')),len(root.findall('.//{*}chart')),sum(p.get('type')=='media' for p in root.findall('.//{*}ph'))
if __name__=='__main__':
 if len(sys.argv)!=3:raise SystemExit('Usage: compare_content.py A.pptx B.pptx')
 for i,(a,b) in enumerate(zip_longest(content(sys.argv[1]),content(sys.argv[2])),1):
  if not a or not b:print(i,'페이지 수 차이');continue
  print(f'[{i}] {a[0]} / {b[0]}')
  if a[3:]!=b[3:]:print('표·차트·영상 자리 수 확인',a[3:],b[3:])
  for name,x,y in [('A',a,b),('B',b,a)]:
   if x[2]-y[2]:print(name,'추가 확인',', '.join((x[2]-y[2]).keys()))
   if a[1]!=b[1]:print(name,x[1])

