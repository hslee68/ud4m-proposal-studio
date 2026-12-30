"""Apply or audit UD4M paragraph spacing and final slide. Requires lxml."""
from zipfile import ZipFile,ZIP_DEFLATED
from lxml import etree as X
import re,sys,posixpath
from pathlib import Path
A='{http://schemas.openxmlformats.org/drawingml/2006/main}'
P='{http://schemas.openxmlformats.org/presentationml/2006/main}'
R='{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
def encode(x):return X.tostring(x,encoding='UTF-8',xml_declaration=True,standalone=True)
def run(src,dst=None):
 with ZipFile(src) as z:d={k:z.read(k) for k in z.namelist()}
 rel={v.get('Id'):posixpath.normpath(posixpath.join('ppt',v.get('Target'))).lstrip('/') for v in X.fromstring(d['ppt/_rels/presentation.xml.rels'])}
 pages=[rel[e.get(R+'id')] for e in X.fromstring(d['ppt/presentation.xml']).find(P+'sldIdLst')]
 errors=[];n=0;changes=0
 for f in pages+[k for k in d if re.fullmatch(r'ppt/(slideLayouts/slideLayout|slideMasters/slideMaster)\d+.xml',k)]:
  root=X.fromstring(d[f]);page=f in pages
  if f==pages[-1]:
   end=''.join(root.itertext()).lower()
   if not any(v in end for v in ['감사합니다','감사드립니다','질의응답','thank you','q&a','contact','상담 안내','@']):errors.append('Missing dedicated closing slide')
  for par in root.iter(A+'p'):
   if not ''.join(par.itertext()).strip():continue
   n+=1
   pr=par.find(A+'pPr')
   if pr is None:pr=X.Element(A+'pPr');par.insert(0,pr)
   shape=next(par.iterancestors(P+'sp'),None)
   role=shape.find('.//'+P+'cNvPr').get('name','') if shape is not None else ''
   ph=shape.find('.//'+P+'ph') if shape is not None else None
   title=ph is not None and ph.get('type')in ('title','ctrTitle')
   sz=max([float(r.get('sz'))/100 for r in par.iter(A+'rPr') if r.get('sz')]+[0])
   if not sz:sz=float(pr.find(A+'defRPr').get('sz','0'))/100 if pr.find(A+'defRPr')is not None else 0
   old=pr.find(A+'lnSpc/'+A+'spcPts')
   lh=int(old.get('val'))/100 if old is not None else 0
   if title and not sz:sz=48
   if not sz:sz=lh/1.25 if lh else 14
   multi=len(par.getparent().findall(A+'p'))>1 or par.find(A+'br')is not None
   table=next(par.iterancestors(A+'tc'),None)is not None
   standard={10:16,11:16,12:16,13:17,14:18,14.5:19,15:19,16:21,17:22,18:23,19:24,20:24,21:25,22:26,24:28,26:30,28:32,32:36,44:47,48:52}
   target=standard.get(sz,round(sz*(1.1 if sz>=32 else 1.23),1))
   if lh and (table or sz>48 or (not multi and (sz<14 or sz>26 or role in ('대각선 화살표','장 안내 1','장 안내 2'))) or not page):target=lh
   if title and sz==48:target=52
   if f==pages[0] and role=='상세 설명' and sz in (13,15):target=sz+3
   if role=='Panel heading' and sz==18 and multi and list(par.getparent().findall(A+'p'))[0]==par:target=30
   for index,(tag,val) in enumerate([('lnSpc',round(target*100)),('spcBef',0),('spcAft',0)]):
    el=pr.find(A+tag)
    if el is not None and len(el)==1 and el[0].tag==A+'spcPts' and el[0].get('val')==str(val):continue
    changes+=1
    if not dst:errors.append(f'{f} {role} {tag} expected {val/100}pt')
    if el is not None:pr.remove(el)
    el=X.Element(A+tag);pr.insert(index,el);X.SubElement(el,A+'spcPts',val=str(val))
  if dst:d[f]=encode(root)
 if dst:
  if Path(src).resolve()==Path(dst).resolve():raise ValueError('Choose a new output file')
  with ZipFile(dst,'w',ZIP_DEFLATED)as z:
   for k,v in d.items():z.writestr(k,v)
 print(Path(src).name,len(pages),'slides',n,'paragraphs',changes,'spacing changes',len(errors),'issues')
 for e in errors[:6]:print(e)
 return len(errors)
if __name__=='__main__':sys.exit(int(bool(run(*sys.argv[1:]))))

