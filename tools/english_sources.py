"""Resolve English story, choice and menu text. No archive or game writes."""
import argparse
import hashlib
import json
from collections import Counter
from dialogue_layout import drafts, lines, read_json
from loaded_script import array
from story_source import folder, store, fnv, refs
from school import school, render
from scene import build as opening_text


def en(key):
    return read_json(folder / (key + '.en.json'))


def record(name, source, mode, strings, append=None, changes=None, pages=0):
    path = next(store.glob(name + '_*.bin'))
    _, offset, head, span, _ = path.stem.rsplit('_', 4)
    offset, head, span = map(int, (offset,head,span))
    data = path.read_bytes()[:offset+span]
    offsets, start = array(data,offset)
    meta = dict(offset=offset, head=head, size=span, count=len(offsets),
                tag=fnv(data[offset:]), source_sha256=hashlib.sha256(data).hexdigest())
    if source and any(k in source and v != source[k] for k,v in meta.items()):
        raise ValueError('Source edition mismatch for '+name)
    if start != offset+head or len(data) != offset+span:
        raise ValueError('Invalid bounds for '+name)
    return dict(name=name, **meta, mode=mode, pages=pages, strings=strings,
                append=append or [], changes=changes or [])


def choices():
    terms = {r['slot']: r['en'] for r in en('choices')['rows']}
    short = {**en('interface')['en'], **en('texture')['short']}
    for slot, place in [(843,'field'),(847,'store'),(909,'shopping'),
                        (961,'entrance'),(962,'gate')]:
        terms[slot] = short['map.'+place]
    return terms


def keyboard(doc):
    """Lay out the Latin name keys. Returns strings and reference changes.

    The table is a list of cells. Each cell holds the letter to draw. The
    letter to type comes from KEYS in name_script.py, in the same order.
    """
    from name_script import KEYS, COLUMNS, ROWS
    path = next(store.glob(doc['name']+'_*.bin'))
    old = path.read_bytes()[:doc['offset']]
    faces = ''.join(r['keys'] for r in doc['layout'])
    faces = [doc['labels'].get(c, c) for c in faces]
    if len(faces) != COLUMNS*ROWS or len(KEYS) != len(faces):
        raise ValueError('Key layout does not match')
    for face, key in zip(faces, KEYS):
        wide = doc['labels'].get(key) or (chr(ord(key)+0xfee0) if key != '\0' else '')
        if face != wide:
            raise ValueError(('Key shows a different letter', face, key))
    strings = {i: '' for i in range(doc['count'])}
    cells, offsets = bytearray(b'\1'), []      # offset 0 is a shared empty cell
    slot = 0
    for face in faces:
        if not face:
            offsets.append(0)
            continue
        strings[slot] = face
        offsets.append(len(cells))
        cells += bytes([32, 13, 1, 13, 0, 21, slot])
        slot += 1
    root = 11
    if old[root] != 32:
        raise ValueError('Unexpected keyboard root')
    tree = old[:root]+bytes([32, 13, len(offsets), 14])+b''.join(o.to_bytes(2, 'little') for o in offsets)+cells
    if len(tree) > len(old):
        raise ValueError(('Keyboard too large', len(tree)-len(old)))
    tree += old[len(tree):]
    changes = [[i, len(old[i:i+3]), int.from_bytes(old[i:i+3], 'little'), int.from_bytes(tree[i:i+3], 'little')]
               for i in range(0, len(old), 3) if old[i:i+3] != tree[i:i+3]]
    return strings, None, changes


def scripted():
    breaks = en('layout')['scripts']
    picks = en('choice_slots')['scripts']
    captions = en('caption_slots')['scripts']
    labels = choices()
    content = {s['name']:(s,x) for s,x in drafts()}
    school_rows = {f"1_04_04_{r['no']:02}.ks":r for r in school()}
    opening = '1_04_04_01.ks'
    for name in sorted(set(content) | set(picks) | set(school_rows) | {opening}):
        strings, names = {}, {}
        def put(index, text):
            if index in strings and strings[index] != text:
                raise ValueError(('Conflicting text',name,index))
            strings[index] = text
        pages = 0
        source = None
        cap = captions.get(name,{})
        if name in content:
            source, shared = content[name]
            pages = len(source['rows'])
            names = source['labels']
            for row in source['rows']:
                if row.get('keep_blank'):
                    continue
                key = str(row['slot'])
                text = shared.get(key, row['en'])
                put(row['slot'],r'\n'.join(lines(text,breaks[name].get(key,[]))))
                for field in ('reading','flat'):
                    if field in row:
                        alt = row.get(field+'_en',text)
                        if key in shared:
                            alt = text.replace('$myname2();','$'+'{myname2()}')
                        put(row[field],alt)
                if 'display' in row and row['display'] not in cap.get('captions',[]):
                    put(row['display'],names[str(row['display'])])
        elif name == opening:
            pages = 102
            source = dict(tag='0xe61045a0889e70eb')
            # Passerby and Schoolboy are local aliases. The shared actor
            # table already handles the revealed name.
            for slot, text in enumerate(opening_text()):
                if text and slot != 300:
                    put(slot,text)
        elif name in school_rows:
            source = school_rows[name]
            names = source['labels']
            pages = len(source['rows'])
            for slot, text in enumerate(render(source)):
                if text and str(slot) not in names:
                    put(slot,text)
        for slot, master in picks.get(name,{}).get('slots',{}).items():
            put(int(slot),labels[master])
        added = [names[str(i)] for i in cap.get('captions',[])]
        if added and source['count']!=cap['append_from']:
            raise ValueError(name)
        yield record(name,source,'story',strings,added,cap.get('references'),pages)


def auxiliary():
    mapping = en('speaker_slots')
    yield record('scenario149',en('speakers'),'aliases',{},mapping['aliases'],
                 [[p,1,old,new] for p,old,new in mapping['changes']])
    yield record('scenario316',en('choices'),'selections',choices())
    for key in ('system','keyboard','replays','save_titles','reactions','dialogs','opponents','defaults'):
        doc=en(key)
        # Use display translations only where visible. Retain the original
        # battle IDs, stored player name, default comparisons and voice keys.
        mode = 'display' if key in ('opponents','defaults') else 'text'
        if key == 'keyboard':
            yield record(doc['name'],doc,mode,*keyboard(doc))
            continue
        strings = {r['slot']:r['en'] for r in doc['rows']}
        if key == 'reactions':
            lines = en('battle_layout')['replies']
            for slot,value in strings.items():
                if ' '.join(lines[str(slot)]) != value:
                    raise ValueError('Refresh battle_layout.py for reply %d'%slot)
                strings[slot] = '\n'.join(lines[str(slot)])
        yield record(doc['name'],doc,mode,strings)
    phrases=en('taunts/bindings')
    for table in en('taunts/index')['tables']:
        # The plain version assembles the result from three Japanese
        # fragments. Separate words even when the player picked a decoy.
        suffix = '' if table['prefix'] else ' '
        yield record(table['name'],table,'taunts',
                     {i:table['prefix']+s+(suffix if s else '') for i,s in enumerate(phrases['strings'])},
                     changes=phrases['references'])


def catalog():
    counts = Counter()
    source = refs()
    index = {}
    for collection in (scripted(),auxiliary()):
        for entry in collection:
            name = entry['name']
            if entry['mode']=='story':
                counts['pages'] += entry['pages']
                if entry['pages'] != source[name]['pages']:
                    raise ValueError('Page inventory changed for '+name)
            counts[entry['mode']] += 1
            for key in ('strings','append','changes'):
                entry[key] = len(entry[key])
            index[name] = entry
    logic = [n for n in source if n not in index and not source[n]['options'] and not source[n]['pages']]
    return dict(game='PCSG00829', language='en', notes='Source index only. Display entries are lookups. Keep the stored player name and internal battle and speaker IDs. Changes in english_sources.py use key-relative byte offsets, widths, original and replacement values.',
                counts=counts, no_dialogue_or_choices=logic, resources=index)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args=parser.parse_args()
    if args.write:
        obj=catalog()
        print(obj['counts'])
        (folder/'resources.en.json').write_text(json.dumps(obj,indent=1)+'\n','utf8')
