"""Apply a verified client palette to a copy of the UD4M native template.
Requires lxml. Raster logo sampling additionally requires Pillow. No network calls.
"""
import argparse, re, json, posixpath as pp
from pathlib import Path
from collections import Counter
from zipfile import ZipFile, ZIP_DEFLATED
from lxml import etree as E

A = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
P = '{http://schemas.openxmlformats.org/presentationml/2006/main}'
R = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
DARK, LIGHT = '1F1F1F','FFFFFF'

def parse(c):
    c=c.strip().lstrip('#').upper()
    if not re.fullmatch(r'[0-9A-F]{6}',c):
        raise ValueError('Use a six-digit RGB value')
    return c

def rgb(c): return tuple(bytes.fromhex(c))
def mix(a,b,w):return bytes(round(i*(1-w)+j*w) for i,j in zip(rgb(a),rgb(b))).hex().upper()
def luminance(c):
    def lin(v):
        v=v/255
        return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4
    return sum(w*lin(x) for w,x in zip((.2126,.7152,.0722),rgb(c)))
def contrast(a,b):
    x,y=sorted((luminance(a),luminance(b)))
    return (y+.05)/(x+.05)
def adjust(c,bg,target=4.5):
    to='000000' if bg==LIGHT else LIGHT
    for n in range(101):
        m=mix(c,to,n/100)
        if contrast(m,bg)>=target:return m
    return to

def sample(path):
    from PIL import Image
    with Image.open(path) as im:
        im=im.convert('RGBA')
        if im.width*im.height>18000000:raise ValueError('Use an isolated logo under 18 MP')
        # Count only opaque chromatic pixels. Never modify or recolor source artwork.
        counts=Counter()
        for num,(r,g,b,a) in im.getcolors(maxcolors=1500000) or []:
            if a>=230 and max(r,g,b)-min(r,g,b)>=28:
                counts[bytes((r,g,b)).hex().upper()]+=num
    if not counts:raise ValueError('No reliable color in logo. Check official CI or use --fallback.')
    totals=Counter()
    def bin_id(c):return tuple(v//24 for v in rgb(c))
    for c,v in counts.items():totals[bin_id(c)]+=v
    top,frequency=totals.most_common(1)[0]
    if frequency/sum(totals.values()) < .45:
        raise ValueError('Ambiguous multicolor logo. Check official CI or use --fallback.')
    return next(c for c,n in counts.most_common() if bin_id(c)==top)

def palette(c):
    if c=='1476FF':return [c,'9EC7FF','DCEBFF','70ACFF','B6D5FF','075DCB']
    # Keep a clear step between tints, even for light yellows or dark navies.
    base=adjust(c,LIGHT,2.4)
    return [c,adjust(mix(base,LIGHT,.61),DARK),mix(base,LIGHT,.86),
            adjust(mix(base,LIGHT,.38),DARK),mix(base,LIGHT,.74),adjust(c,LIGHT,5.0)]

def encode(x):return E.tostring(x,encoding='UTF-8',xml_declaration=True,standalone=True)
def getrels(files,path):
    rel=pp.join(pp.dirname(path),'_rels',pp.basename(path)+'.rels')
    if rel not in files:return {}
    return {e.get('Id'):pp.normpath(pp.join(pp.dirname(path),e.get('Target'))).lstrip('/')
            for e in E.fromstring(files[rel]) if e.get('TargetMode')!='External'}
def name(sh):
    cn=sh.find('.//'+P+'cNvPr')
    return cn.get('name','') if cn is not None else ''
def put(sh,txt):
    runs=sh.findall('.//'+A+'t')
    if not runs:return
    runs[0].text=txt
    for r in runs[1:]:r.text=''
def direct(el,c):
    el.tag=A+'srgbClr';el.set('val',c)
    for child in list(el):el.remove(child)
def fillof(sh):
    v=sh.find(P+'spPr/'+A+'solidFill')
    return None if v is None or len(v)==0 else v[0]
def frame(sh):
    t=sh.find('.//'+A+'xfrm')
    if t is None:return None
    a=t.find(A+'off');b=t.find(A+'ext')
    if a is None or b is None:return None
    return int(a.get('x')),int(a.get('y')),int(b.get('cx')),int(b.get('cy'))

def apply(args):
    if args.src.resolve()==args.out.resolve() or args.out.exists():
        raise ValueError('Choose a new file for output. Source stays unchanged.')
    if args.src.suffix.lower()!=args.out.suffix.lower() or args.src.suffix.lower() not in ('.pptx','.potx'):
        raise ValueError('Keep the native PPTX or POTX extension')
    primary=parse(args.primary) if args.primary else sample(args.logo) if args.logo else '1476FF' if args.fallback else None
    if primary and not args.fallback and not (args.client and args.source):
        raise ValueError('Record the client and official source used for the palette')
    if args.project and len(args.project)>22:raise ValueError('Use a project short name of 22 characters or fewer')
    with ZipFile(args.src) as z:files={n:z.read(n) for n in z.namelist()}
    pres='ppt/presentation.xml';p=E.fromstring(files[pres]);rel=getrels(files,pres)
    order={rel[it.get(R+'id')]:i for i,it in enumerate(p.findall(P+'sldIdLst/'+P+'sldId'),1)}
    if primary:
        pal=palette(primary)
        theme='ppt/theme/theme1.xml';tree=E.fromstring(files[theme]);cl=tree.find('.//'+A+'clrScheme')
        cl.set('name',(args.client or 'UD4M')+' / Proposal')
        for i,c in enumerate(pal,1):direct(cl.find(A+'accent'+str(i))[0],c)
        for key,c in [('hlink',pal[-1]),('folHlink',pal[-1])]:direct(cl.find(A+key)[0],c)
        files[theme]=encode(tree)
    count=0
    for part in files:
        if not re.fullmatch(r'ppt/(?:slides/slide|slideLayouts/slideLayout|slideMasters/slideMaster|charts/chart)\d+\.xml',part):continue
        x=E.fromstring(files[part]);links=getrels(files,part)
        if '/charts/' in part:
            if primary and primary!='1476FF' and contrast(primary,LIGHT)<4.5:
                for v in x.findall('.//{*}dLbls/{*}txPr//'+A+'srgbClr'):
                    if v.get('val')==LIGHT and contrast(primary,DARK)>contrast(primary,LIGHT):direct(v,DARK)
                for dl in x.findall('.//{*}dLbl'):
                    if dl.find('{*}idx').get('val')=='2':
                        for v in dl.findall('.//'+A+'srgbClr'):
                            if v.get('val')==LIGHT:direct(v,DARK if contrast(primary,DARK)>contrast(primary,LIGHT) else LIGHT)
            files[part]=encode(x)
            continue
        ly=next((t for t in links.values() if '/slideLayouts/' in t),None)
        lay=E.fromstring(files[ly]) if ly and '/slides/' in part else x
        lid=lay.find(P+'cSld').get('name','')[:2]
        inherited={name(s):frame(s) for s in lay.findall('.//'+P+'sp')}
        panels=[]
        for sh in x.findall('.//'+P+'sp'):
            nm=name(sh)
            if nm=='바닥글' and args.project:put(sh,args.project)
            if nm=='문서 머리글' and (args.client or args.project):
                put(sh,'   /   '.join([s for s in (args.client,args.project or '사업 제안') if s]))
            if nm.startswith('목차 쪽수 '):
                a=sh.find('.//'+A+'hlinkClick')
                dst=links.get(a.get(R+'id')) if a is not None else None
                if dst not in order:raise ValueError('Restore link for '+nm)
                put(sh,str(order[dst]).zfill(2))
                if part in order:count+=1
            if nm=='페이지 번호' and part in order:put(sh,str(order[part]))
            if not primary or primary=='1476FF':continue
            bb=frame(sh) or inherited.get(nm)
            fill=fillof(sh)
            own=fill.get('val') if fill is not None else None
            under=None
            if bb:
                xx,yy,w,h=bb;mid=(xx+w/2,yy+h/2)
                for (l,t,bw,bh),f in panels:
                    if l<=mid[0]<=l+bw and t<=mid[1]<=t+bh:under=f
                if own:panels.append((bb,own))
            if own=='accent1' and nm in ('원형 바탕','상단 리본') and lid not in ('07','01') and contrast(primary,LIGHT)<3:
                direct(fill,pal[-1])
            tx=sh.find(P+'txBody')
            if tx is None:continue
            for el in tx.iter(A+'schemeClr'):
                if el.get('val')=='accent1':
                    bg=LIGHT if nm.startswith('목차 번호') else DARK
                    if contrast(primary,bg)<4.5:direct(el,adjust(primary,bg))
            if own=='accent1' or (own is None and under=='accent1') or nm=='장 번호' or (lid=='14' and nm=='Title'):
                if contrast(primary,DARK)>contrast(primary,LIGHT):
                    for el in tx.iter(A+'srgbClr'):
                        if el.get('val') in (LIGHT,'D2D2D2','E5E5E5'):direct(el,DARK)
                    if nm=='키워드':
                        for el in sh.findall(P+'spPr/'+A+'ln//'+A+'srgbClr'):
                            if el.get('val')==LIGHT:direct(el,DARK)
        files[part]=encode(x)
    with ZipFile(args.out,'x',ZIP_DEFLATED,compresslevel=6) as out:
        for n,data in files.items():out.writestr(n,data)
    return dict(client=args.client,source=args.source,mode='logo estimate' if args.logo else 'fallback' if args.fallback else 'official' if args.primary else 'navigation',palette=pal if primary else None,toc_page_numbers=count,slides=len(order))

if __name__=='__main__':
    c=argparse.ArgumentParser(description=__doc__)
    c.add_argument('src',type=Path);c.add_argument('out',type=Path)
    g=c.add_mutually_exclusive_group()
    g.add_argument('--primary');g.add_argument('--logo',type=Path);g.add_argument('--fallback',action='store_true')
    c.add_argument('--client');c.add_argument('--source');c.add_argument('--project')
    print(json.dumps(apply(c.parse_args()),ensure_ascii=False))
