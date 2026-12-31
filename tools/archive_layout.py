"""Map outer MDF signatures only. A signature does not validate a member."""
import argparse
import json
import re
import struct
from pathlib import Path
from kbo import extract, ROOT

def headers(path):
    data = path.read_bytes()
    offsets = [m.start() for m in re.finditer(rb'mdf\x00', data) if m.start()+10 <= len(data)]
    members = []
    for off, end in zip(offsets, offsets[1:] + [len(data)]):
        size, cmf, flg = struct.unpack_from('<IBB', data, off+4)
        zlib = (cmf & 15) == 8 and (cmf >> 4) <= 7 and (cmf*256+flg)%31 == 0
        members.append(dict(offset=off,span_to_next=end-off,declared_size=size,zlib_header=zlib))
    assert offsets and offsets[0] == 0, path
    return dict(bytes=len(data),signatures=len(offsets),possible_zlib=sum(m['zlib_header'] for m in members),
                declared_total=sum(m['declared_size'] for m in members),candidates=members)

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('app',type=Path)
    ap.add_argument('--write',action='store_true')
    options = ap.parse_args()
    extract((options.app/'sce_sys/param.sfo').read_bytes())
    result = {}
    for kind in ['scenario','font']:
        for suf in ['_info.psb.m','_body.bin']:
            name = kind+suf
            h = result[name] = headers(options.app/name)
            print(name,{k:v for k,v in h.items() if k!='candidates'})
            print(h['candidates'][:2])
    if options.write:
        (ROOT/'work/source/archive_layout.json').write_text(json.dumps(result,indent=2)+'\n')
