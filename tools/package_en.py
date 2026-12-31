"""Package and reapply the manual in a clean scratch tree. No live install."""
from argparse import ArgumentParser
from base64 import b64encode
import io
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import struct
from xml.etree import ElementTree
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from PIL import Image
from kbo import WORK, TITLE, ROOT, require, sha
from lookup import DATA, dialogue, run, verify

V = "0.1.5"
BASE = WORK / 'emulator/vita3k/portable/fs/ux0/app' / TITLE
PAGES = Path('sce_sys/manual')
OUT = WORK / 'output'
STAGE = WORK / 'source' / '0.1.4'


def trophies():
    t = json.loads((DATA/'trophies.en.json').read_text(encoding='utf8'))
    raw = (BASE/'sce_sys/trophy/NPWR10515_00/TROPHY.TRP').read_bytes()
    require(sha(raw)==t['sha256'], 'Trophy source changed')
    size, count, stride = struct.unpack_from('>QII',raw,8)
    require(size==len(raw) and (count,stride)==(31,64),'Unexpected TRP')
    entries={}
    end=64+count*stride
    for i in range(count):
        name, pos, length = struct.unpack_from('>32sQQ',raw,64+i*stride)
        require(end<=pos and pos+length<=size,'TRP entry outside file')
        end = pos+length
        entries[name.rstrip(b'\0')] = raw[pos:end]
    require(entries[b'TROP.SFM']==entries[b'TROP_00.SFM'],'Check trophy variants')
    items=ElementTree.fromstring(entries[b'TROP.SFM']).findall('trophy')
    for source,row in zip(items,t['rows'],strict=True):
        require(source.get('id')==row['id'] and source.findtext('name') and source.findtext('detail')
                and row['title'] and row['detail'],'Check trophy '+row['id'])
        row['tier']=dict(P='Platinum',G='Gold',S='Silver',B='Bronze')[source.get('ttype')]
        row['hidden']=source.get('hidden')=='yes'
    print(len(items),'trophy pairs checked',sum(r['hidden'] for r in t['rows']),'hidden')
    return t


def build():
    verify()
    manifest=json.loads((WORK/'source/inventory.json').read_text(encoding='utf8'))
    names=[PAGES/f"{i:03}.png" for i in range(1,13)]
    manual=json.loads((DATA/'manual.en.json').read_text(encoding='utf8'))
    screens=json.loads((DATA/'screens.en.json').read_text(encoding='utf8'))
    require(all((run/(s['frame']+'.png')).is_file() for s in screens), "Missing UI capture")
    pages=[]
    content=io.BytesIO()
    with ZipFile(content,'w',compression=ZIP_DEFLATED) as zipout:
        for i,name in enumerate(names):
            raw=(BASE/name).read_bytes()
            require(sha(raw)==manifest['files'][name.as_posix()]['sha256'],f"Changed source {name}")
            if i:
                raw=(STAGE/name).read_bytes()
                require(len(raw)<=(BASE/name).stat().st_size, f"Check size of {name}")
                zipout.writestr(ZipInfo(name.as_posix()),raw,compress_type=ZIP_DEFLATED)
            pages.append(dict(title=manual[i-1]['title'] if i else 'Cover',
                              image='data:image/png;base64,'+b64encode(raw).decode('ascii')))
    with TemporaryDirectory(dir=WORK/'source') as tmp, ZipFile(content) as archive:
        scratch=Path(tmp)
        shutil.copytree(BASE/PAGES,scratch/PAGES)
        require(archive.namelist()==[p.as_posix() for p in names[1:]], "Unexpected patch entries")
        archive.extractall(scratch)
        for i,name in enumerate(names):
            expected=(STAGE if i else BASE)/name
            require(expected.read_bytes()==(scratch/name).read_bytes(), f"Readback failed {name}")
            with Image.open(scratch/name) as image:
                require(image.size==(960,544) and image.mode=='P',f"Unexpected format {name}")
                image.load()
    html=(ROOT/'tools/reader.html').read_text(encoding='utf8')
    extra=json.loads((DATA/'apr04_end.en.json').read_text(encoding='utf8'))
    story=dict(dialogue,rows=list(dialogue['rows']))
    for row in extra['rows']:
        frame=Path('..')/extra['capture']/row['frame']
        require((run/frame).is_file(), 'Missing ending capture')
        story['rows'].append(dict(row,frame=frame.as_posix()))
    data=json.dumps([story,screens,pages,trophies()],ensure_ascii=False).replace('</','<\\/')
    return {f'{TITLE}-English-{V}.html':html.replace('__DATA__',data).encode(),
            f'{TITLE}-Manual-EN-{V}.zip':content.getvalue()}


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--write",action="store_true")
    args=p.parse_args()
    for name,content in build().items():
        print(name, len(content), sha(content))
        if args.write:
            (OUT/name).write_bytes(content)
            require((OUT/name).read_bytes()==content,"Output write failed")
    if not args.write:
        print("Dry run. The clean copy matched all 12 pages. No outputs saved.")

