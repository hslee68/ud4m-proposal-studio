"""Run with Python from any folder. Operates only on disposable copies."""
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED
import subprocess
import sys
from lxml import etree as ET
import template
from typography import A, P, C, process


def test(kind, folder):
    draft, clean, broken, repaired = [folder/(x+'.pptx') for x in ('draft','clean','broken','repaired')]
    template.start(kind,draft)
    def export(a,b):
        subprocess.run([sys.executable,'-X','utf8',str(Path(__file__).with_name('template.py')),
                        'export',kind,str(a),str(b)],check=True)
    export(draft,clean)
    categories = set()
    with ZipFile(clean) as src, ZipFile(broken,'x',ZIP_DEFLATED) as dst:
        for key in src.namelist():
            data = src.read(key)
            if key.startswith(('ppt/slides/slide','ppt/charts/chart','ppt/slideMasters/slideMaster')) and key.endswith('.xml'):
                root = ET.fromstring(data)
                for p in root.iter(A+'p'):
                    for fmt in p.iter(A+'rPr',A+'defRPr',A+'endParaRPr'):
                        fmt.set('b','1')
                        fmt.set('spc','245')
                        for f in ('latin','ea','cs'):
                            fmt.find(A+f).set('typeface','Arial')
                    p.find(A+'pPr/'+A+'lnSpc/'+A+'spcPts').set('val','9900')
                    if next(p.iterancestors(A+'tc'),None) is not None:categories.add('table')
                    if p.find(A+'fld') is not None:categories.add('field')
                    if next(p.iterancestors(C+'chartSpace'),None) is not None:categories.add('chart')
                    if p.find(A+'r') is not None:categories.add('text')
                data = ET.tostring(root,encoding='UTF-8',xml_declaration=True,standalone=True)
            dst.writestr(key,data)
    assert {'field','chart','text'} <= categories,categories
    with ZipFile(template.source(kind)) as ref:
        try:
            process(broken,template.source(kind),template.slides(ref))
        except ValueError as err:
            assert 'Typography mismatch' in str(err)
        else:
            raise AssertionError('Failed to detect corrupt typography')
    export(broken,repaired)
    template.check(kind,repaired)
    with ZipFile(clean) as a, ZipFile(repaired) as b:
        assert a.namelist()==b.namelist()
        for key in a.namelist():
            assert a.read(key)==b.read(key),key
    print('RESTORED',kind,sorted(categories))


def test_extra():
    from typography import normalize
    # The four shipped decks use text shapes for table-like layouts.
    # Also exercise a native cell and nested text without template IDs.
    root = ET.Element(P+'spTree')
    group = ET.SubElement(root,P+'grpSp')
    for tag in (P+'sp', P+'graphicFrame'):
        obj = ET.SubElement(group,tag)
        ET.SubElement(obj,P+'cNvPr',name='본문' if tag==P+'sp' else 'Table',id='100')
        if tag==P+'graphicFrame':
            for sub in ('tbl','tr','tc'):
                obj = ET.SubElement(obj,A+sub)
        p = ET.SubElement(ET.SubElement(obj,A+'txBody'),A+'p')
        for value in ('테스트','test'):
            r = ET.SubElement(p,A+'r')
            ET.SubElement(r,A+'t').text = value
    assert normalize(root,None,False,False,False)==(4,2)
    for p,font,spc,leading in zip(root.iter(A+'p'),('Pretendard','Pretendard SemiBold'),('-22','-16'),('2100','2100')):
        assert p.find(A+'pPr/'+A+'lnSpc/'+A+'spcPts').get('val')==leading
        for fmt in p.iter(A+'rPr'):
            assert fmt.find(A+'ea').get('typeface')==font and fmt.get('spc')==spc and fmt.get('b')=='0'
    assert normalize(root,None,False,False,False)==(4,0)
    print('RESTORED native cell + group')


if __name__=='__main__':
    test_extra()
    for kind in template.TEMPLATES:
        with TemporaryDirectory() as tmp:
            test(kind,Path(tmp))
