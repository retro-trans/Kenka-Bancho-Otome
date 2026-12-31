"""Bind the master choice IDs to exact standalone strings in each loaded scene.
Never touch [seladd ...] commands, conditions, targets, indices or battle formulas.
"""
import argparse
import json
from collections import Counter
from loaded_script import array, load, store
from story_source import desc, folder, save


def table(f):
    _, offset, head, size, _ = f.stem.rsplit('_', 4)
    offset, head, size = map(int, (offset, head, size))
    body = f.read_bytes()[:offset + size]
    values, start = array(body, offset)
    if start != offset + head:
        raise ValueError(f.name)
    return {body[start+i:body.index(0, start+i)]: j for j, i in enumerate(values)}


def mapping():
    master = load(316)
    choices = json.loads((folder / 'choices.en.json').read_text('utf8'))
    if choices['source_sha256'] != desc(master)['source_sha256']:
        raise ValueError('Wrong master file')
    labels = {row['slot']: row['en'] for row in choices['rows']}
    grouped = {}
    for row in master.root['list']:
        if row['selects']:
            ids = [sel['text'].idx for sel in row['selects']]
            grouped.setdefault(row['storage'], []).append((row['target'], ids))
    scripts = {}
    pending = {}
    uses = Counter()
    for name, blocks in grouped.items():
        local = next(store.glob(name + '_*.bin'), None)
        counts = Counter(i for _, group in blocks for i in group)
        uses.update(counts)
        if not local:
            pending[name] = {key: ids for key, ids in blocks}
            continue
        slots = table(local)
        bindings = {}
        for i in sorted(counts):
            k = master.strings[i].encode('utf8')
            if k not in slots or not labels[i]:
                raise ValueError((name, i, labels.get(i)))
            bindings[str(slots[k])] = i
        scripts[name] = dict(uses=sum(counts.values()), slots=bindings)
    if dict(uses) != {r['slot']: r['uses'] for r in choices['rows']}:
        raise ValueError('Selection counts changed')
    return dict(source='choices.en.json', description='Script-local text slot to master choice ID. Unbound file entries use scene labels and master IDs only.',
                uses=sum(uses.values()), scripts=scripts, unbound=pending)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    data = mapping()
    print(len(data['scripts']), 'files with', sum(s['uses'] for s in data['scripts'].values()),
          'of', data['uses'], 'selection uses bound.', len(data['unbound']), 'files awaiting local slots.')
    path = folder / 'choice_slots.en.json'
    save(path, data, False)
    if a.write:
        if path.is_file():
            previous = json.loads(path.read_text('utf8'))
            if any(data['scripts'].get(k) != v for k, v in previous['scripts'].items()):
                raise ValueError('Previous slot association changed')
        path.write_text(json.dumps(data, indent=2)+'\n', 'utf8')
