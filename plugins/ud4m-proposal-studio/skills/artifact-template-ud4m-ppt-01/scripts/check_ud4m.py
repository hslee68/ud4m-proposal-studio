"""Read-only structural checks for a UD4M PPTX or POTX. Uses Python 3.9+."""
from argparse import ArgumentParser
import json
from io import BytesIO
from pathlib import Path
from posixpath import dirname, basename, join, normpath
from urllib.parse import unquote
from xml.etree import ElementTree as ET
from zipfile import ZipFile, BadZipFile

R = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'


def check(path, template=False):
    shared=json.loads((Path(__file__).resolve().parent.parent/'common'/'tokens.json').read_text(encoding='utf8'))
    errors, notes, charts, media = [], [], [], []
    def expect(ok, msg):
        if not ok:
            errors.append(msg)
    with ZipFile(path) as z:
        expect(z.testzip() is None, 'Broken ZIP member')
        def xml(n):
            return ET.fromstring(z.read(n))
        def rel(part):
            rp = join(dirname(part),'_rels',basename(part)+'.rels')
            links = {}
            if rp in z.namelist():
                for item in xml(rp):
                    if item.get('TargetMode') == 'External':
                        continue
                    target = unquote(item.get('Target')).split('#')[0]
                    links[item.get('Id')] = normpath(join(dirname(part), target)).lstrip('/')
            return links
        pres = 'ppt/presentation.xml'
        p = xml(pres)
        size = p.find('{*}sldSz')
        expect(int(size.get('cx'))*9 == int(size.get('cy'))*16,'Canvas is not 16:9')
        links = rel(pres)
        slides = [links[a.get(R+'id')] for a in p.findall('./{*}sldIdLst/{*}sldId')]
        masters = [links[a.get(R+'id')] for a in p.findall('./{*}sldMasterIdLst/{*}sldMasterId')]
        expect(bool(slides), 'No slides')
        kind = next((i.get('ContentType','') for i in xml('[Content_Types].xml') if i.get('PartName')=='/'+pres),'')
        ext = {'.pptx':'presentation','.potx':'template'}.get(path.suffix.lower(),'unknown')
        expect(kind.endswith('presentationml.'+ext+'.main+xml'),'Extension and content type differ')
        layouts = []
        for m in masters:
            master = xml(m)
            mlinks = rel(m)
            layouts.extend(mlinks[e.get(R+'id')] for e in master.findall('.//{*}sldLayoutId'))
            style = master.find('.//{*}titleStyle/{*}lvl1pPr')
            font = style.find('{*}defRPr') if style is not None else None
            line = style.find('{*}lnSpc/{*}spcPts') if style is not None else None
            expect(font is not None and font.get('sz')=='4800' and font.get('spc')=='-96' and
                any(f.get('typeface')=='Pretendard SemiBold' for f in font), 'Master title style: '+m)
            expect(line is not None and line.get('val')=='5200','Master title spacing: '+m)
        if template:
            expect((len(masters),len(layouts),len(slides))==(1,25,25),'Expected 1 master, 25 layouts and 25 slides')
            expect(all(l in z.namelist() for l in layouts),'Broken master-layout link')
        for i, part in enumerate(slides,1):
            s, links = xml(part), rel(part)
            prefix = f'Slide {i}: '
            titles = [a for a in s.findall('.//{*}sp') if any(x.get('type') in ('title','ctrTitle') for x in a.findall('.//{*}ph'))]
            expect(len(titles)==1, prefix+'Expected one editable title')
            for title in titles:
                for run in title.findall('.//{*}rPr'):
                    if i==1:continue
                    ext=title.find('./{*}spPr/{*}xfrm/{*}ext')
                    ts=4400 if ext is not None and int(ext.get('cx'))<=230*12700 and run.get('sz')=='4400' else 4800
                    if run.get('sz','4800')!=str(ts) or run.get('spc','-96')!=str(-ts//50) or any(
                        x.get('typeface') not in ('Pretendard SemiBold','+mj-lt','+mj-ea') for x in run
                        if x.tag.endswith(('}latin','}ea'))):
                        notes.append(prefix+'Check local title override')
                        break
            names = [a.get('name','') for a in s.findall('.//{*}cNvPr')]
            expect('UD4M CI 2024 Blue' in names, prefix+'Check editable logo')
            # On presentation export the physical slide parts may have different filenames.
            shapes={x.find('.//{*}cNvPr').get('name'):x for x in s.findall('.//{*}sp')}
            def words(obj):return ''.join(v.text or '' for v in obj.findall('.//{*}t')).strip()
            def target(obj):
                anchor=obj.find('.//{*}hlinkClick')
                return links.get(anchor.get(R+'id')) if anchor is not None else None
            fields=[x for x in s.findall('.//{*}fld') if x.get('type','').lower()=='slidenum']
            if i>1:
                expect(len(fields)==1, prefix+'Expected a native page-number field')
                for titlekey in ['제목 머리글','바닥글']:
                    expect(titlekey in shapes and words(shapes[titlekey]),prefix+'Missing '+titlekey)
            elif template:expect(not fields,'Cover number should be hidden')
            if template and len(slides)==25:
                starts=(3,8,13,18)
                if i==2:
                    for j,t in enumerate(starts,1):
                        title='목차 제목 '+str(j)
                        num='목차 쪽수 '+str(j)
                        dest=xml(slides[t-1])
                        titleobj=next((o for o in dest.findall('.//{*}sp') if o.find('.//{*}cNvPr').get('name')=='Title'),None)
                        expect(title in shapes and titleobj is not None and words(shapes[title])==words(titleobj),prefix+'Section heading mismatch')
                        expect(num in shapes and words(shapes[num])==str(t).zfill(2),prefix+'Stale agenda number')
                        for role in ['목차 번호 ','목차 제목 ','목차 설명 ','목차 쪽수 ']:
                            nm=role+str(j)
                            expect(nm in shapes and target(shapes[nm])==slides[t-1],prefix+'Incorrect TOC link '+nm)
                elif i in starts:
                    expect('장 번호' in shapes and words(shapes['장 번호'])==str(starts.index(i)+1).zfill(2),prefix+'Incorrect divider')
                elif i>3:
                    section=max(k for k in starts if k<i)
                    expect('제목 머리글' in shapes and target(shapes['제목 머리글'])==slides[section-1],prefix+'Incorrect heading link')
                logo=next((x for x in s.findall('.//{*}pic') if x.find('.//{*}cNvPr').get('name')=='UD4M CI 2024 Blue'),None)
                expect(logo is not None and target(logo)==slides[1],prefix+'Missing return to contents')
            for key,sh in shapes.items():
                if key.startswith('목차 쪽수 '):
                    targetpage=target(sh)
                    expect(targetpage in slides and words(sh).isdigit() and int(words(sh))==slides.index(targetpage)+1,prefix+'Outdated contents page '+key)
            found = [links.get(a.get(R+'id')) for a in s.findall('.//{*}hlinkClick') if 'hlinksldjump' in a.get('action','').lower()]
            expect(all(k in slides for k in found),prefix+'Broken slide link')
            def box(obj):
                if obj is None:return None
                tr=obj.find('./{*}spPr/{*}xfrm')
                if tr is None:return None
                return tuple(int(tr[j//2].get(k))/12700 for j,k in enumerate(('x','y','cx','cy')))
            allobjects={v.find('.//{*}cNvPr').get('name'):v for v in s.find('.//{*}spTree') if v.find('.//{*}cNvPr') is not None}
            expect('문서 머리글' in shapes and bool(words(shapes['문서 머리글'])),prefix+'Missing document header')
            expect(not any(n.startswith('탭 ') for n in names),prefix+'Remove top navigation tabs')
            for role,coords in shared['positions'].items():
                if i==1 and role in ('페이지 번호','바닥글'):continue
                pos=box(allobjects.get(role))
                expect(bool(pos and all(abs(a-b)<1 for a,b in zip(pos,coords))),prefix+'Check common position '+role)
            if i>1:
                hb=box(shapes.get('제목 머리글'))
                tb=box(shapes.get('Title'))
                expect(bool(hb and tb and abs(hb[0]-tb[0])<1 and abs(tb[1]-hb[1]-hb[3]-shared['headingGap'])<1 and abs(hb[3]-16)<1),prefix+'Check heading position and 8pt spacing')
                if hb:
                    runs=shapes['제목 머리글'].findall('.//{*}rPr')
                    expect(bool(runs) and all(x.get('sz')=='1200' for x in runs),prefix+'Heading must be 12pt')
            ph = [a for a in s.findall('.//{*}ph') if a.get('type')=='media']
            if ph or s.find('.//{*}videoFile') is not None:
                media.append(i)
            if template and i in (15,16):
                expect(bool(ph),prefix+'Missing media placeholder')
                ls = [v for v in links.values() if v in layouts]
                expect(any(any(a.get('type')=='media' for a in xml(v).findall('.//{*}ph')) for v in ls),prefix+'Missing media layout')
            for cell in s.findall('.//{*}chart'):
                charts.append(i)
                cp = links.get(cell.get(R+'id'))
                if not cp or cp not in z.namelist():
                    errors.append(prefix+'Broken chart')
                    continue
                chart = xml(cp)
                ed = chart.find('.//{*}externalData')
                book = rel(cp).get(ed.get(R+'id')) if ed is not None else None
                if not book or book not in z.namelist() or not book.endswith('.xlsx'):
                    errors.append(prefix+'Chart has no embedded workbook')
                    continue
                with ZipFile(BytesIO(z.read(book))) as wb:
                    expect(wb.testzip() is None and 'xl/workbook.xml' in wb.namelist(),prefix+'Workbook is unreadable')
                if template and i==20:
                    expect(chart.find('.//{*}dLbls') is not None,prefix+'Missing native labels')
                    manual = [a.find('{*}idx').get('val') for a in chart.findall('.//{*}dLbl') if a.find('.//{*}manualLayout') is not None]
                    if not {'1','2'}.issubset(manual):
                        notes.append(prefix+'Recheck saved positions of labels 2 and 3')
        if template:
            expect(charts==[20], 'Template requires native chart on slide 20')
            expect({15,16}.issubset(media), 'Template requires both demonstration layouts')
        elif not media:
            notes.append('No demonstration layout or video detected')
        if not charts and not template:
            notes.append('No native chart detected. Check whether the brief includes a chart.')
        print(f'{len(slides)} slides / {len(masters)} master(s) / {len(layouts)} layouts / chart pages {charts} / media pages {media}')
    for msg in notes:
        print('REVIEW', msg)
    for msg in errors:
        print('FAIL',msg)
    import runpy
    if runpy.run_path(str(Path(__file__).with_name('check_spacing.py')))['run'](path):
        errors.append('Spacing or closing validation failed')
        print('FAIL Check paragraph spacing and closing slide')
    if not errors:
        print('Structural checks passed. Verify rendering, text, tab destinations and editing separately.')
    return int(bool(errors))

if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('path', type=Path)
    cli.add_argument('--template',action='store_true',help='Require full 25-slide template, native chart and two media layouts')
    args = cli.parse_args()
    try:
        raise SystemExit(check(args.path,args.template))
    except (OSError,KeyError,ValueError,ET.ParseError,BadZipFile) as error:
        cli.exit(2,'Cannot inspect file: '+str(error)+'\n')


