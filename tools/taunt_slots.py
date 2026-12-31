"""Assign the English three-part challenges to existing PSB string references."""
import argparse
import json
from collections import Counter, defaultdict
from loaded_script import array, keys, Script, store
from story_source import folder, desc

path = folder / 'taunts'


def read(name):
    return json.loads((path / name).read_text('utf8'))


def items(d, p):
    if d[p] != 32:
        raise ValueError(('list', p))
    offsets, end = array(d, p + 1)
    return [end + offset for offset in offsets]


def field(s, p, key):
    if s.d[p] != 33:
        raise ValueError(('record', p))
    ids, z = array(s.d, p + 1)
    offsets, end = array(s.d, z)
    return end + offsets[ids.index(s.keys.index(key))]


def uses(table, files):
    d = table.d
    _, root = keys(d)
    groups = items(d, field(table, root, 'list'))
    for g, (base, f) in enumerate(zip(groups, files, strict=True)):
        source = read(f)
        if source['set'] != g:
            raise ValueError(f)
        for i, (at, row) in enumerate(zip(items(d, base), source['rows'], strict=True)):
            if row['index'] != i:
                raise ValueError((f, i))
            for j, column in enumerate(items(d, at)):
                seen = set()
                for k, (pair, option) in enumerate(zip(items(d, column), row['options'], strict=True)):
                    ref, score = items(d, pair)
                    n = d[ref] - 20
                    old = int.from_bytes(d[ref+1:ref+1+n], 'little')
                    if n not in (1, 2) or old != option['slots'][j] or table.object(score) != option['score']:
                        raise ValueError((g, i, j, k, 'source reference'))
                    en = option['parts'][j]
                    if not en.isascii() or not en.strip() or en.lower() in seen:
                        raise ValueError((g, i, j, k, en))
                    seen.add(en.lower())
                    yield ref + 1, n, old, en


def assign(rows, count):
    # Each string referenced by even one one-byte field must stay below 256.
    weights = defaultdict(Counter)
    narrow = set()
    for _, size, old, text in rows:
        weights[text][old] += 1
        if size == 1:
            narrow.add(text)
    if len(narrow) > 256 or len(weights) > count:
        raise ValueError('Too many distinct fragments for the original fields')
    slots = {}
    free = set(range(count))
    for domain, allowed in [(narrow, set(range(256))), (set(weights) - narrow, set(range(count)))]:
        # Keep original references when possible. Resolve ties in slot order.
        ordered = sorted((-n, old, en) for en in domain for old, n in weights[en].items() if old in allowed)
        for _, old, en in ordered:
            if en not in slots and old in free:
                slots[en] = old
                free.remove(old)
        for en in sorted(domain - set(slots)):
            slot = min(free & allowed)
            slots[en] = slot
            free.remove(slot)
    return slots, len(narrow)


def plan():
    index = read('index.en.json')
    tables = []
    for manifest in index['tables']:
        s = Script(next(store.glob(manifest['name'] + '_*.bin')))
        if any(manifest[key] != value for key, value in desc(s).items()):
            raise ValueError(s.name)
        tables.append(s)
    if tables[0].d[:tables[0].pos] != tables[1].d[:tables[1].pos]:
        raise ValueError('The two challenge lists have different layouts')
    rows = list(uses(tables[1], index['files']))
    mapping, narrow = assign(rows, len(tables[1].strings))
    texts = [''] * len(tables[1].strings)
    references = []
    for p, n, old, en in rows:
        slot = mapping[en]
        texts[slot] = en
        if slot != old:
            references.append([p, n, old, slot])
    sizes = {}
    for t, manifest in zip(tables, index['tables'], strict=True):
        size = t.head + sum(len(v) + len(manifest['prefix']) + 1 +
                            int(bool(v) and not manifest['prefix']) for v in texts)
        sizes[t.name] = dict(required=size, available=t.size)
    print(len(rows), 'parts,', len(mapping), 'English strings,', narrow, 'short IDs,',
          len(references), 'reassigned references', sizes)
    return dict(notes='Reference tuples are offset from the start of the key data, byte width, original slot and English slot. Apply only to both exact objects identified by index.en.json. Prefix each table as specified there.',
                sizes=sizes, references=references, strings=texts)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    data = plan()
    if args.write:
        (path / 'bindings.en.json').write_text(json.dumps(data, indent=1) + '\n', 'utf8')
