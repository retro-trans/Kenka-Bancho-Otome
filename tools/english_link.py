"""Plan the PCSG00829 English string tables. The plan contains no game text.

The optional language file contains English bytes and ranges to copy from
the matching local original. It cannot supply commands, audio or a game.
"""
import argparse
from itertools import chain
import json
from pathlib import Path
from struct import pack
from english_sources import scripted, auxiliary, folder, store, fnv
from loaded_script import array


def integer(n, width):
    return n.to_bytes(width, 'little')


def link(entry):
    name = entry['name']
    origin, size = entry['offset'], entry['size']
    path = next(store.glob(name + '_*.bin'))
    data = path.read_bytes()[:origin+size]
    offsets, text = array(data, origin)
    changes = sorted(entry['changes'])
    last = 0
    for pos,width,old,new in changes:
        if (width not in (1,2,3) or pos<last or pos+width>origin or
                data[pos:pos+width]!=integer(old,width)):
            raise ValueError((name, 'Unexpected reference', pos))
        integer(new,width)
        last = pos+width
    count = len(offsets) + len(entry['append'])
    length = max(data[origin]-12,(count.bit_length()+7)//8)
    stride = data[origin+1+data[origin]-12]-12
    header = bytes([12+length])+integer(count,length)+bytes([12+stride])
    start = len(header)+count*stride
    parts, moves, index = bytearray(), [], bytearray(header)
    if any(not 0<=k<len(offsets) for k in entry['strings']):
        raise ValueError((name, 'Unknown slot'))
    # In-place scripts retain the PSB's original text pointer even when
    # a caption adds an offset. The relocated actor table gets a new one.
    bias = 0 if entry['mode']=='aliases' else start-entry['head']
    for slot in range(count):
        index.extend(integer(len(parts)+bias,stride))
        if slot in entry['strings'] or slot>=len(offsets):
            value = (entry['strings'][slot] if slot<len(offsets) else
                     entry['append'][slot-len(offsets)])
            if '\0' in value:
                raise ValueError((name,slot,'Embedded null'))
            parts.extend(value.encode('utf8')+b'\0')
        else:
            pos = text+offsets[slot]
            n = data.index(0,pos)+1-pos
            src, dst = pos-origin, start+len(parts)
            if moves and moves[-1][0]+moves[-1][2]==src and moves[-1][1]+moves[-1][2]==dst:
                moves[-1][2] += n
            else:
                moves.append([src,dst,n])
            parts.extend(bytes(n))
    body = bytes(index+parts)
    # Validate the exact pointer convention used on the Vita, including
    # appended slots. A two-byte drift can turn a command into a filename.
    linked, header_end = array(body, 0)
    base = start if entry['mode']=='aliases' else entry['head']
    if header_end!=start or base+linked[0]!=start or any(
            base+x>=len(body) or body[base+x-1]!=0 for x in linked[1:]):
        raise ValueError((name,'Bad string table offsets'))
    mode = entry['mode']
    alias = mode=='aliases'
    lookup = mode=='display'
    if not alias and len(body)>size:
        raise ValueError((name, 'Too large', len(body)-size))
    plan = dict(name=name, mode=mode, offset=origin, head=entry['head'], size=size,
                source=fnv(data), slots=count, header=start, stride=stride,
                bytes=len(body), copies=len(moves), edits=len(changes),
                placement='lookup' if lookup else 'redirect' if alias else 'original')
    # Display-only entries are not safe to install in the corresponding
    # source table. Those names also participate in lookups and save data.
    if lookup:
        return plan, None
    # Pick a byte known to differ, to skip installed tables cheaply. Only
    # literal header bytes or explicit replacement text at unchanged offsets
    # qualify. Never infer a match from a copied slot.
    probe = next((i+1 for i in range(min(entry['head'],start)-1,-1,-1)
                  if body[i]!=data[origin+i]),0)
    if not probe and not lookup and not alias:
        probe=next((start+offsets[i]+1 for i,value in entry['strings'].items()
                    if value and data[text+offsets[i]]!=value.encode('utf8')[0]),0)
    record = bytearray(pack('<10IQ',len(name),origin,entry['head'],size,
                            start,len(body),len(moves),len(changes),int(alias),
                            probe,int(plan['source'],16)))
    record.extend(name.encode('ascii'))
    record.extend(body)
    for move in moves:
        record.extend(pack('<3I',*move))
    for edit in changes:
        record.extend(pack('<4I',*edit))
    return plan, record


def prepare(language=None,write=False):
    records, plans = [], []
    for entry in chain(scripted(),auxiliary()):
        plan, record = link(entry)
        plans.append(plan)
        if record:
            records.append(record)
    if write:
        result = dict(game='PCSG00829', notes='Original and English byte limits, including original command strings. Only the actor alias table requires separate storage. Display lookups are not original table replacements.', tables=plans)
        (folder/'placement.en.json').write_text(json.dumps(result,indent=1)+'\n','utf8')
    if language:
        if language.name!='KboEnglish.dat' or language.resolve().parent!=folder.parents[1]/'emulator'/'english-build':
            raise ValueError('Use the local English staging directory')
        language.write_bytes(b'KBO829E1'+pack('<I',len(records))+b''.join(records))
    print(len(plans),'table plans,',len(records),'installable,',
          sum(r['bytes'] for r in plans if r['placement']=='redirect'),'bytes of separate storage')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--write',action='store_true',help='Write the English placement inventory')
    p.add_argument('--language',type=Path,help='Stage a local language file at build time')
    args=p.parse_args()
    prepare(args.language,args.write)
