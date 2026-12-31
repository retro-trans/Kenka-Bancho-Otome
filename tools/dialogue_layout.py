"""Plan in-game line breaks in English drafts. No game launch or patch building."""
import argparse
from collections import Counter
from functools import lru_cache
import hashlib
from itertools import combinations
import json
from story_source import folder, store, Script

WIDTH = 665
NAME = '$myname2();'
LOOSE = set('a an the my your its his her our their this that to of in on for at from with if or and but by'.split())
LINKED = set('you we i they he she what who when where why how would could should can will have has'.split())
PAIRS = {'entrance ceremony', 'middle school', 'high school', 'little brother',
         'big brother', 'big sis', 'martial arts', 'student council', 'first time',
         'right now', 'thank you', 'senior year', 'hot springs', 'new year'}


def read_json(path):
    return json.loads(path.read_text(encoding='utf8'))


@lru_cache(maxsize=1)
def advances():
    # Regular textfont24. No texture data needed.
    font = Script(next(store.glob('metrics_247337_7_30_247424.bin')))
    return {char: int(info['width']) for char, info in font.root['code'].items()}


def width(text):
    # Allow up to six full-width characters even if the player uses Japanese.
    table = advances()
    return sum(table[c] for c in text.replace(NAME, 'W' * 6)) + text.count(NAME) * (144 - 6 * table['W'])


def cuts(text, limit=WIDTH):
    if width(text) <= limit:
        return ()
    words = text.split(' ')
    gap = width(' ')
    x = [0]
    penalties = [0]
    for i, word in enumerate(words):
        x.append(x[-1] + width(word) + gap)
        clean = word.rstrip(')"')
        if clean.endswith(('.', '!', '?', '--')) and not clean.endswith(('Mr.', 'Mrs.', 'Ms.', 'Dr.')):
            score = -47000
        elif clean.endswith((',', ':')):
            score = -14000
        elif word.lower() in LOOSE:
            score = 22000
        elif word.lower() in LINKED:
            score = 8500
        else:
            score = 0
        if i + 1 < len(words) and (word + ' ' + words[i+1]).lower().rstrip('.,!?') in PAIRS:
            score += 64000
        penalties.append(score)
    n = len(words)
    for parts in (2, 3):
        target = x[-1] // parts - gap
        if target > limit:
            continue
        best = None
        for points in combinations(range(1, n), parts - 1):
            cursor, cost = 0, 0
            for end in points + (n,):
                length = x[end] - x[cursor] - gap
                if length > limit:
                    break
                cost += (length - target)**2 + penalties[end]
                if end < n and words[end][0] in ',!?.' and not words[end].startswith('...'):
                    cost += 80000
                cursor = end
            else:
                best = min(best, (cost, points)) if best else (cost, points)
        if best:
            return best[1]
    raise ValueError('Shorten this English page: ' + text)


def lines(text, points):
    words = text.split(' ')
    return [' '.join(words[a:b]) for a, b in zip((0, *points), (*points, len(words)))]


def drafts():
    shared = read_json(folder / 'shared.en.json')['scripts']
    for path in sorted((folder / 'story').glob('*.en.json')):
        scene = read_json(path)
        stem = scene['name'].removesuffix('.ks')
        yield scene, shared.get(stem, {})


def plan():
    scripts = {}
    counts = Counter()
    stamp = hashlib.sha256()
    for scene, shared in drafts():
        name = scene['name']
        slot_cuts = {}
        for row in scene['rows']:
            slot = str(row['slot'])
            value = shared.get(slot, row['en'])
            stamp.update(f'{name} {slot} {value}\n'.encode('utf8'))
            points = cuts(value)
            if points:
                slot_cuts[slot] = list(points)
            counts[len(points) + 1 if value else 0] += 1
        scripts[name] = slot_cuts
    return dict(advance_limit=WIDTH, player_width=144, digest=stamp.hexdigest(),
                notes='Word positions before which to insert a literal backslash-n. Zero-based. Dialogue only. Keep history and readings flat.',
                scripts=scripts), counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    data, counts = plan()
    print(len(data['scripts']), 'drafts;', sum(counts.values()), 'pages;', dict(sorted(counts.items())))
    if args.write:
        (folder / 'layout.en.json').write_text(json.dumps(data, indent=1) + '\n', encoding='utf8')


if __name__ == '__main__':
    main()
