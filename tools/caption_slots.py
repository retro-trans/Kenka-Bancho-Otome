"""Keep voice actors' lookup names when story text overrides the caption.

Only caption references in texts[][1] may change. Some strings double as
actor IDs even if this scene never uses the actor under their real name.
"""
import argparse
import json
from dialogue_layout import drafts
from story_source import load, folder, store, Script
from choice_slots import table
from taunt_slots import keys, items, field


def captions():
    actors = {entry['name'].encode() for entry in load(149).root['list']}
    # In the original school corridor block, speaker A is shown as C
    # using the same string as the actor in the following lines.
    corridor={'name':'1_04_04_05.ks','rows':[{'display':115}]}
    for scene, _ in [(corridor, {})] + list(drafts()):
        labels = sorted({r['display'] for r in scene['rows'] if 'display' in r})
        if not labels:
            continue
        file = next(store.glob(scene['name'] + '_*.bin'))
        ids = table(file)
        reserved = {ids[key] for key in actors if key in ids}
        separate = sorted(set(labels) & reserved)
        if not separate:
            continue
        s = Script(file)
        next_slot = len(s.strings)
        extra = {old:next_slot+j for j,old in enumerate(separate)}
        _, root = keys(s.d)
        changes = {}
        for section in items(s.d, field(s,root,'scenes')):
            if not s.object(section).get('texts'):
                continue
            for row in items(s.d, field(s,section,'texts')):
                ref = items(s.d,row)[1]
                old = getattr(s.object(ref),'idx',None)
                if old not in extra:
                    continue
                size = s.d[ref]-20
                if size not in (1,2) or extra[old] >= 1 << (8*size):
                    raise ValueError((s.name,old,ref))
                changes[ref+1] = [size, old, extra[old]]
        if {record[1] for record in changes.values()} != set(extra):
            raise ValueError(s.name)
        yield s.name, dict(append_from=next_slot, captions=separate,
                           references=[[p,*changes[p]] for p in sorted(changes)])


if __name__ == '__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--write',action='store_true')
    options=ap.parse_args()
    data=dict(notes='Resolve captions from the story labels in the specified order. Append to the script string table and keep the original slots intact. Tuples hold offset from key data, byte count, source slot, new slot.',
              scripts=dict(captions()))
    print(len(data['scripts']),'scripts with caption IDs shared with the actor table')
    if options.write:
        (folder/'caption_slots.en.json').write_text(json.dumps(data,indent=1)+'\n','utf8')
