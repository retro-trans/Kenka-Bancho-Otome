"""Keep interrupted English drafts locally, in page order, until editorial sign-off."""
import argparse
import json
import re
import sys
from story_source import Script, store, folder, readings, script, save, refs, load


def source(stem):
    if not re.fullmatch(r'[A-Za-z0-9_]+', stem):
        raise ValueError(stem)
    return Script(next(store.glob(stem + '.ks_*.bin')))


def cast_for(s):
    return {t.idx: t for _, _, row in readings(s) for t in row[:2]
            if t and t not in ('player', 'player?')}


def suggestions():
    return {'箕輪斗々丸':'Minowa','教師':'Teacher','金春貴之':'Konparu','吉良麟太郎':'Kira',
            '吉良希':'Nozomi','みんな':'Everyone','ヤンキー１':'Punk A','ヤンキー２':'Punk B','ヤンキー３':'Punk C',
            'プロデューサー':'Producer','牧田順一':'Makita','牧田':'Makita','舎弟一同':'Underlings',
            '吉良義信':'Mr. Kira','ヤクザ１':'Yakuza A','ヤクザ２':'Yakuza B',
            '獅子吼ヤンキー１':'Shishiku A','獅子吼ヤンキー２':'Shishiku B',
            '２年ヤンキー１':'2nd Year A','２年ヤンキー２':'2nd Year B','２年ヤンキー３':'2nd Year C',
            '工藤':'Kudo','工藤尚宏':'Kudo','前川':'Maekawa','前川剛':'Maekawa',
            '菊川':'Kikukawa','菊川智也':'Kikukawa','園長':'Director','坂口春生':'Sakaguchi',
            '鬼ヶ島ひかる':'Hikaru','鬼ヶ島鳳凰':'Houoh','未良子裕太':'Mirako','？？？':'???',
            '１年ヤンキー１':'1st Year A','１年ヤンキー２':'1st Year B','１年ヤンキー３':'1st Year C'}


def show(s, first, last):
    for i, (label, n, t) in enumerate(readings(s), 1):
        if first <= i <= last:
            if n == 1:
                print(label)
            print(i, getattr(t[0], 'idx', '-'), t[2].replace(r'\n', '').replace('　',''), t[1] or '')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('stem')
    ap.add_argument('--show', type=int, nargs=2)
    ap.add_argument('--add', type=int)
    ap.add_argument('--edit', action='store_true')
    ap.add_argument('--names', type=json.loads, default={})
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--finish', action='store_true')
    a = ap.parse_args()
    s = source(a.stem)
    path = folder / 'drafts' / (a.stem + '.json')
    dest = folder / 'story' / (a.stem + '.en.json')
    speakers = cast_for(s)
    if path.exists():
        data = json.loads(path.read_text('utf8'))
    else:
        known = suggestions()
        data = dict(rows=[], cast={str(i):known.get(t) for i,t in speakers.items()})
    data['cast'].update(a.names)
    rows = data['rows']
    count = sum(1 for _ in readings(s))
    if a.add or a.edit:
        if dest.exists():
            raise FileExistsError(dest)
        fragment = sys.stdin.read().strip()
        if a.add:
            if len(rows)+1 != a.add:
                raise ValueError(('Expected next page', len(rows)+1))
            rows.extend(fragment.splitlines())
        if a.edit:
            for k, value in json.loads(fragment).items():
                if not 1 <= int(k) <= len(rows):
                    raise ValueError(k)
                print(k, rows[int(k)-1], '=>', value)
                rows[int(k)-1] = value
        if len(rows) > count:
            raise ValueError(('Too many pages', len(rows), count))
        print(a.stem, len(rows), '/', count, rows[a.add-1] if a.add else '', rows[-1])
        if a.write:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', 'utf8')
    if a.finish:
        cast = {t:data['cast'][str(i)] for i,t in speakers.items()}
        if not all(cast.values()):
            raise ValueError(cast)
        result = script(s, rows, cast)
        print(result['labels'], rows[0], rows[-1])
        save(dest, result, a.write)
    if a.show:
        show(s,*a.show)
    elif not (a.add or a.edit or a.finish):
        print(a.stem, len(rows), '/', count, 'last:', rows[-1:] or '-')
        print({i:(t,data['cast'].get(str(i))) for i,t in speakers.items()})
        master = load(316)
        en = {r['slot']:r['en'] for r in json.loads((folder/'choices.en.json').read_text('utf8'))['rows']}
        for opt in refs()[s.root['name']]['options']:
            if opt['slots'][0]!=857 and 'dummyselect' in opt['label']:
                print(opt['label'], [(i,master.strings[i],en.get(i)) for i in opt['slots']])
        show(s,len(rows)+1,len(rows)+80)


if __name__ == '__main__':
    main()
