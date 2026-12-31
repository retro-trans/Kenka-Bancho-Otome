"""Plan English display aliases without renaming actors, voices or save keys.

The PSB list has 182 entries but only 178 distinct records. The first four
have dynamic or anonymous aliases. Their treatment belongs to the game.
"""
import argparse
from collections import Counter
from dialogue_layout import read_json
from story_source import load, desc, folder
from taunt_slots import field, items, keys


def plan():
    doc = read_json(folder / 'speakers.en.json')
    s = load(149)
    if any(doc[k] != v for k,v in desc(s).items()):
        raise ValueError('Unexpected actor table')
    names = {r['slot']:r['en'] for r in doc['rows']}
    _, root = keys(s.d)
    addresses = sorted(set(items(s.d, field(s, root, 'list'))[4:]))
    records = {pos:s.object(pos) for pos in addresses}
    labels = {p:names[r['name'].idx] for p,r in records.items()}
    # In this version a record is 44 bytes. Use a short reference at
    # least every fourth record so that a nearby empty file field remains
    # available within the original one-byte object offsets.
    anchors = set(addresses[::-4])
    texts = list(dict.fromkeys([labels[p] for p in sorted(anchors)] + list(labels.values())))
    slots = {v:i+len(s.strings) for i,v in enumerate(texts)}
    patches = []
    for p, name in labels.items():
        if s.d[p:p+23] != bytes.fromhex('21 0d 08 0d 00 01 02 03 05 06 09 0a 0d 08 0d 00 02 04 05 02 07 11 13'):
            raise ValueError(('Unknown actor fields', p))
        base = p+23
        level = items(s.d, field(s,p,'level'))[1]
        if s.d[base:base+4] != bytes.fromhex('05 2c 15 00') or s.d[level:level+2] != s.d[base:base+2]:
            raise ValueError(('The level value or empty string changed',p))
        # The numeric 44 also occurs at level[1]. Reuse that occurrence
        # for key 10, leaving the old two-byte number free for the alias.
        # Longer aliases share an identical empty string in the next anchor.
        slot = slots[name]
        ref = bytes((21,slot)) if slot<256 else bytes((22,slot&255,slot>>8))
        empty = base+2
        if slot>=256:
            q = min(a for a in anchors if a>p)
            if slots[labels[q]]>=256:
                raise ValueError('Expected a short anchor')
            empty = field(s,q,'file')
        changes = {p+15:level-base, p+16:0, p+19:empty-base}
        changes.update({base+j:b for j,b in enumerate(ref)})
        for offset, value in changes.items():
            if not 0<=value<=255:
                raise ValueError(('Offset overflow',offset))
            if s.d[offset]!=value:
                patches.append([offset,s.d[offset],value])
    print(len(records),'fixed names,',len(texts),'distinct aliases,',len(patches),'byte differences')
    return dict(source='speakers.en.json', notes='For the exact scenario149 table only. Append the English aliases after slot 192 in the separate lookup table, widening the count field to two bytes. Byte triplets refer to the original key data, expected value, new value. The name map, audio settings and existing strings stay unchanged.',
                aliases=texts, changes=patches)


if __name__ == '__main__':
    import json
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args=parser.parse_args()
    result=plan()
    if args.write:
        (folder/'speaker_slots.en.json').write_text(json.dumps(result,indent=1)+'\n','utf8')
