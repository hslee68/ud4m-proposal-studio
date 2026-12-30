"""Check Type B separator and cover geometry by element role."""
from zipfile import ZipFile
from xml.etree import ElementTree as ET
import sys,re
def check(src):
    errors=[]
    count=0
    with ZipFile(src) as f:
        pres=ET.fromstring(f.read('ppt/presentation.xml'))
        rid=pres.find('{*}sldIdLst')[-1].get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id')
        import posixpath
        end=next(a.get('Target') for a in ET.fromstring(f.read('ppt/_rels/presentation.xml.rels')) if a.get('Id')==rid)
        last=ET.fromstring(f.read(posixpath.normpath(posixpath.join('ppt',end)).lstrip('/')))
        words=''.join(a.text or '' for a in last.findall('.//{*}t')).lower()
        if not any(v in words for v in ('감사합니다','상담','문의','질의응답','thank you','contact','q&a','@')):
            errors.append('Check missing dedicated Type B closing slide')
        for name in f.namelist():
            if not re.fullmatch(r'ppt/slides/slide[0-9]+.xml',name):continue
            root=ET.fromstring(f.read(name))
            shapes={o.find('.//{*}cNvPr').get('name'):o for o in root.findall('.//{*}sp')}
            def require(ok,issue):
                if not ok:errors.append(name+' '+issue)
            if name.endswith('/slide1.xml'):
                o=shapes.get('상세 설명')
                require(o is not None,'missing cover abstract')
                if o is not None:
                    for p in o.findall('.//{*}pPr'):
                        for key in ['spcBef','spcAft']:
                            require(p.find('{*}'+key+'/{*}spcPts') is not None and p.find('{*}'+key+'/{*}spcPts').get('val')=='0','paragraph gap')
                        lh=p.find('{*}lnSpc/{*}spcPts')
                        require(lh is not None and int(lh.get('val'))<=1800,'cover leading')
            if '장 안내 1' in shapes:
                count+=1
                for key in ['장 번호','대각선 화살표','장 안내 2']:
                    require(key in shapes,'missing '+key)
                if '장 번호' in shapes:
                    number=shapes['장 번호']
                    require(number.find('.//{*}hlinkClick') is not None,'missing chapter link')
                    require(number.find('.//{*}rPr').get('sz')=='22200','number font')
                    require(int(number.find('.//{*}xfrm/{*}ext').get('cx'))>=360*12700,'number width')
    if count==0:errors.append('no section dividers')
    if errors:raise SystemExit('\n'.join(errors))
    print('Cover and',count,'section dividers passed')
if __name__=='__main__':check(sys.argv[1])

