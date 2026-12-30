"""UD4M Proposal Studio. Start from the packaged deck and check every edited slide."""
import argparse, hashlib, sys, tempfile, shutil, json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from posixpath import dirname, basename, join, normpath
from lxml import etree as ET
import check_ud4m, check_spacing, check_type_b

BASE = Path(__file__).resolve().parents[1]
TEMPLATES = json.loads((BASE/'common/templates.json').read_text(encoding='utf-8'))
P='{http://schemas.openxmlformats.org/presentationml/2006/main}'
R='{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
TAG='{urn:ud4m:proposal:1}source'
URI='{F17E2598-09D7-43D8-B64E-92112D283285}'
def xml(z,key):
    return ET.fromstring(z.read(key),ET.XMLParser(resolve_entities=False,no_network=True))
def refs(z,key):
    rel=join(dirname(key),'_rels',basename(key)+'.rels')
    return {a.get('Id'):normpath(join(dirname(key),a.get('Target'))).lstrip('/') for a in xml(z,rel) if a.get('TargetMode')!='External'}
def slides(z):
    key='ppt/presentation.xml'
    pr=xml(z,key)
    links=refs(z,key)
    return [links[x.get(R+'id')] for x in pr.find(P+'sldIdLst')]
def source(kind):
    info=TEMPLATES[kind]
    path=BASE/'assets'/info['file']
    if hashlib.sha256(path.read_bytes()).hexdigest()!=info['sha256']:
        raise ValueError('Template missing or modified. Reinstall the verified plugin.')
    return path
def start(kind,path):
    # Clone every member, including layouts, themes, relationships and media.
    with ZipFile(source(kind)) as z:
        ids={key:i for i,key in enumerate(slides(z),1)}
        with ZipFile(path,'x',ZIP_DEFLATED,compresslevel=3) as dst:
            for key in z.namelist():
                if key not in ids:
                    dst.writestr(key,z.read(key))
                    continue
                r=xml(z,key)
                ext=r.find(P+'extLst')
                if ext is None:ext=ET.SubElement(r,P+'extLst')
                prop=ET.SubElement(ext,P+'ext',uri=URI)
                ET.SubElement(prop,TAG,nsmap={'ud4m':'urn:ud4m:proposal:1'},template=kind,sha256=TEMPLATES[kind]['sha256'],slide=str(ids[key]))
                dst.writestr(key,ET.tostring(r,encoding='UTF-8',xml_declaration=True,standalone=True))
    print('CLONED',kind,len(ids),path)

def inspect(kind,path,strict=True):
    errors=[]
    logo=(BASE/'assets/ud4m_logo_new2024_blue.png').read_bytes()
    with ZipFile(source(kind)) as orig, ZipFile(path) as z:
        keys=slides(z)
        ref=slides(orig)
        size=xml(z,'ppt/presentation.xml').find(P+'sldSz')
        if (size.get('cx'),size.get('cy'))!=('12192000','6858000'):errors.append('Expected 960 x 540 pt')
        if len(keys)<2:errors.append('Missing cover or closing')
        for i,key in enumerate(keys,1):
            def need(ok,msg):
                if not ok:errors.append(f'{i}: {msg}')
            r=xml(z,key)
            links=refs(z,key)
            def name(o):return o.find('.//'+P+'cNvPr').get('name','')
            if strict:
                tags=r.findall('./'+P+'extLst/'+P+'ext/'+TAG)
                marker=tags[0] if len(tags)==1 else {}
                idx=int(marker.get('slide','0'))
                need(marker.get('template')==kind and marker.get('sha256')==TEMPLATES[kind]['sha256'] and 1<=idx<=len(ref),'Missing or wrong template provenance: use start')
                if i==1:need(idx==1,'Wrong cover source')
                elif i==len(keys):need(idx==len(ref),'Wrong closing source')
                else:need(1<idx<len(ref),'Unexpected cover or closing in body')
                if 1<=idx<=len(ref):
                    proto=xml(orig,ref[idx-1])
                    need(r.get('showMasterSp','1')==proto.get('showMasterSp','1'),'Master visibility changed')
                    need(any(v.startswith('ppt/slideLayouts/') and v in z.namelist() for v in links.values()),'Slide layout detached')
            pics=r.findall('.//'+P+'pic')
            def islogo(pic):
                blip=pic.find('./{*}blipFill/{*}blip')
                target=links.get(blip.get(R+'embed')) if blip is not None else None
                return target in z.namelist() and z.read(target)==logo
            need(any(islogo(x)for x in pics),'Missing original logo image')
            shapes=r.findall('.//'+P+'sp')
            titles=[x for x in shapes if any(a.get('type') in ('ctrTitle','title')for a in x.findall('.//'+P+'ph'))]
            need(len(titles)==1,'Expected native title')
            for title in titles:
                need(all(a.get('typeface','').startswith(('Pretendard','+mj')) for run in title.findall('.//{*}rPr') for a in run if a.tag.endswith(('}latin','}ea'))),'Unexpected title font')
            if i>1:need(any(f.get('type','').lower()=='slidenum' for f in r.findall('.//{*}fld')),'Missing page field')
            edge=i in (1,len(keys))
            divider=any(name(x)=='장 번호' for x in shapes) and any(name(x)=='장 안내 1' for x in shapes)
            if strict and idx in (3,8,13,18):need(divider,'Missing section number')
            if edge or divider:
                if kind=='A':
                    panels=[x for x in shapes if name(x)=='사선 패널' and x.find('./{*}spPr/{*}custGeom') is not None]
                    need(len(panels)>=(2 if i==1 else 1),'Missing A diagonal panels')
                    if edge:need(any(name(x)=='원형 바탕' for x in shapes) and len(pics)>=2,'Missing A icon backing or visual')
                    if i==1:need(any(abs(int(off.get('x'))-7915275)<25400 for x in panels for off in x.findall('./{*}spPr/{*}xfrm/{*}off')),'A cover panel moved')
                elif kind=='C':
                    blocks=[x for x in shapes if name(x).startswith('연구제안 블록') and x.find('./{*}spPr/{*}custGeom') is not None]
                    need(len(blocks)>=3 and len(pics)>=2,'Missing C geometric blocks or photo')
                else:
                    need(any(name(x)=='대각선 화살표' for x in shapes),'Missing B arrow')
                    if i==len(keys):need(len(pics)>=2,'Missing B closing photo')
    if errors:
        raise ValueError('Type '+kind+' failed: '+str(len(errors))+' issues\n'+'\n'.join(errors[:8]))
    print('PASS',kind,'origin + geometry' if strict else 'geometry only',len(keys))
def check(kind,path,strict=True):
    inspect(kind,path,strict)
    if kind.startswith('B'):check_type_b.check(path)
    if check_ud4m.check(path):raise ValueError('Common checks failed')
def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=['start','audit','check','export'])
    cli.add_argument('kind',choices=sorted(TEMPLATES))
    cli.add_argument('path',type=Path)
    cli.add_argument('output',nargs='?',type=Path)
    a=cli.parse_args()
    if a.path.suffix.lower()!='.pptx':cli.error('PPTX input required')
    if a.action=='start':return start(a.kind,a.path)
    if a.action in ('audit','check'):return check(a.kind,a.path,a.action=='check')
    if not a.output or a.output.suffix.lower()!='.pptx' or a.output.exists():cli.error('New output.pptx required')
    inspect(a.kind,a.path)
    with tempfile.TemporaryDirectory() as d:
        tmp=Path(d)/'checked.pptx'
        if check_spacing.run(a.path,tmp):raise ValueError('Spacing or closing failed')
        check(a.kind,tmp)
        with tmp.open('rb') as inp,a.output.open('xb') as out:shutil.copyfileobj(inp,out)
    print('EXPORTED',a.output)
if __name__=='__main__':
    try:main()
    except (ValueError,KeyError,OSError) as e:sys.exit(str(e))

