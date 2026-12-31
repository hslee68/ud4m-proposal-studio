"""UD4M Proposal Studio. Start from the packaged deck and check every edited slide."""
import argparse, hashlib, sys, tempfile, shutil, json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from posixpath import dirname, basename, join, normpath
from lxml import etree as ET
import typography, check_ud4m, check_spacing, check_type_b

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
from copy import deepcopy
from io import BytesIO
from PIL import Image

def layout_c(r,idx,proto):
    tree=r.find('.//'+P+'spTree')
    def label(x):return x.find('.//'+P+'cNvPr').get('name','')
    def move(a,x,y,w,h):
        t=a.find('.//{*}xfrm')
        for el,key,v in zip([t[0],t[0],t[1],t[1]],['x','y','cx','cy'],[x,y,w,h]):
            el.set(key,str(round(v*12700)))
    specs={1:[(536,126,134),(604,382,178),(707,472,76)],25:[(536,126,134),(510,387,150),(612,472,72)],2:[(85,196,88),(318,453,82)]}
    if idx in (3,8,13,18):
        specs[idx]=[(696,267,310),(834,128,133),(834,406,133)]
        move(next(a for a in tree[2:] if label(a)=='장 번호'),616,200.5,160,133)
    if idx not in specs:return
    for a in list(tree)[2:]:
        n=label(a)
        if n.startswith('연구제안 블록 ') and int(n.split()[-1]) in ([5000,5001] if idx==2 else [5008,5009,5010] if idx==25 else [7100,7101,7102,7103]):
            tree.remove(a)
    seq=max(int(v.get('id')) for v in tree.iter(P+'cNvPr'))
    at=next((j for j,a in enumerate(tree) if j>1 and a.find('.//{*}t') is not None),len(tree))
    for j,(x,y,w) in enumerate(specs[idx]):
        a=deepcopy(proto)
        v=a.find('.//'+P+'cNvPr')
        v.set('id',str(seq+j+1))
        v.set('name','연구제안 블록 '+str((5000 if idx==2 else 5008 if idx==25 else 7100)+j))
        move(a,x-w/2,y-w/2,w,w)
        tree.insert(at+j,a)

def distortion(pic,z,links):
    b=pic.find('./{*}blipFill/{*}blip')
    path=links.get(b.get(R+'embed')) if b is not None else None
    if not path or not path.lower().endswith(('.jpg','.jpeg','.png','.webp')):return False
    t=pic.find('./{*}spPr/{*}xfrm/{*}ext')
    if t is None:return False
    with Image.open(BytesIO(z.read(path))) as im:w,h=im.size
    c=pic.find('./{*}blipFill/{*}srcRect')
    if c is not None:
        w*=1-sum(float(c.get(k,'0')) for k in 'lr')/100000
        h*=1-sum(float(c.get(k,'0')) for k in 'tb')/100000
    return min(w,h)<=0 or abs(int(t.get('cx'))*h/(max(1,int(t.get('cy')))*w)-1)>.055

def start(kind,path):
    # Clone every member, including layouts, themes, relationships and media.
    with ZipFile(source(kind)) as z:
        ids={key:i for i,key in enumerate(slides(z),1)}
        if kind=='C':proto=next(x for x in xml(z,slides(z)[2]).iter(P+'sp') if x.find('.//'+P+'cNvPr').get('name')=='연구제안 블록 7100')
        with ZipFile(path,'x',ZIP_DEFLATED,compresslevel=3) as dst:
            for key in z.namelist():
                if key not in ids:
                    dst.writestr(key,z.read(key))
                    continue
                r=xml(z,key)
                if kind=="C":layout_c(r,ids[key],proto)
                links=refs(z,key)
                for pic in r.iter(P+'pic'):
                    if not distortion(pic,z,links):continue
                    fill=pic.find('./{*}blipFill')
                    src=fill.find('./{*}srcRect')
                    if src is None:
                        src=ET.Element('{http://schemas.openxmlformats.org/drawingml/2006/main}srcRect')
                        fill.insert(1,src)
                    with Image.open(BytesIO(z.read(links[fill.find('./{*}blip').get(R+'embed')]))) as im:w,h=im.size
                    e=pic.find('./{*}spPr/{*}xfrm/{*}ext')
                    ratio=int(e.get('cx'))*h/(int(e.get('cy'))*w)
                    for pair,factor in [('lr',ratio),('tb',1/ratio)]:
                        total=max(0,round(100000*(1-factor)))
                        left=min(total,max(0,round((total+int(src.get(pair[0],'0'))-int(src.get(pair[1],'0')))/2)))
                        src.set(pair[0],str(left));src.set(pair[1],str(total-left))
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
            for a in pics:
                need(not distortion(a,z,links),'Image ratio: '+name(a))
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
    if strict:
        with ZipFile(source(kind)) as orig:typography.process(path,source(kind),slides(orig))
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
    with tempfile.TemporaryDirectory() as d:
        tmp=Path(d)/'checked.pptx'
        with ZipFile(source(a.kind)) as orig:typography.process(a.path,source(a.kind),slides(orig),tmp)
        check(a.kind,tmp)
        with tmp.open('rb') as inp,a.output.open('xb') as out:shutil.copyfileobj(inp,out)
    print('EXPORTED',a.output)
if __name__=='__main__':
    try:main()
    except (ValueError,KeyError,OSError) as e:sys.exit(str(e))
