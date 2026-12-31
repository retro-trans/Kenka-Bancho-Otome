"""Check script identity, localized slot coverage and actual game line bands."""
from pathlib import Path
from school import WORK, ROOT, school, render, generate
from pages import masks
import json,sys,numpy as np
from kbo import require

def test(run=None):
    require((ROOT/'tools/scene.inc').read_text(encoding='utf8')==generate(),'Regenerate scene.inc')
    for s in school():
        table=render(s)
        source=WORK/f"source/apr{s['no']:02}.json"
        if source.is_file():
            raw=json.loads(source.read_text(encoding='utf8'))
            for k in ('offset','head','size','count','tag'):
                require(raw[k]==s[k],k)
            dialogue={int(i) for i,t in raw['text'].items() if t.startswith(('\u300c','\uff08'))}
            translated={i for i,t in enumerate(table) if t is not None}
            require(translated==dialogue|set(map(int,s['labels'])),s['name'])
            for row in s['rows']:
                slot=row['slot']
                original=raw['text'][str(slot)]
                if 'flat' in row:
                    flat=raw['text'][str(row['flat'])]
                    require(original.replace(r'\n','')==flat,'Unmatched variant')
        print(s['name'],len(s['rows']),'pages')
        if run:
            dest=run/{2:'facultyFinal',3:'gateFinal',4:'entry',5:'hall',6:'roof'}[s['no']]
            pages=json.loads((dest/'pages.json').read_text())
            for j,(r,p) in enumerate(zip(s['rows'],pages,strict=True),1):
                glyph,ink=masks(dest/p['frame'])
                visible=sum(np.count_nonzero(ink[n:n+27,:660])>=6 for n in [0,38,76])
                require(glyph>=190 and visible==len(table[r['slot']].split(r'\n')),f"{s['name']} page {j} bands {visible}")
if __name__=='__main__':
    test(Path(sys.argv[1]) if len(sys.argv)>1 else None)

