"""Identify the taunt text frames independently of PSB name, size and load order."""
import argparse
import json
from battle_layout import STYLES
from story_source import WORK, folder, store, Script, fnv

def frames():
    motions = {}
    styles = dict(zip('漢気覚冷技怒恋嘲笑', STYLES, strict=True))
    layouts = json.loads((folder/'battle_layout.en.json').read_text('utf8'))['cards']
    for source in sorted(store.glob('*_137*_*_*_14528.bin')):
        script = Script(source)
        for name, obj in script.root['object'].items():
            if name not in styles or 'text' not in obj['motion']:
                continue
            key = 'tanka_serifu_' + styles[name]
            layer = obj['motion']['text']['layer'][0]
            at = {f['time']:f['content'] for f in layer['frameList'] if f.get('content')}
            labels = {}
            for row in layouts[key]['designs']:
                index = row['frame']
                sprite = at[index]
                icon = sprite['icon']
                tex = script.root['source'][sprite['src']]
                rect = tex['icon'][icon]
                labels[icon] = dict(frame=index, texture=sprite['src'],
                    rect=[rect[k] for k in ('left','top','width','height')],
                    anchor=[rect[k] for k in ('originX','originY')])
            motions[key] = dict(offset=script.pos+44, tag=fnv(script.d),labels=labels)
    if set(motions)!=set(layouts):
        raise ValueError('Missing card source '+repr(set(layouts)-set(motions)))
    return dict(game='PCSG00829',source='../translation/en/battle_layout.en.json',
        notes='Use the named style and frame to retrieve the English lines. The tag covers the PSB from the key table to the end of strings. The two victory and defeat sprites use separate left and right words. Alternate costumes are candidates only. Match the sprite geometry before using them.',
        results={outcome:['battle_result_'+outcome+'_'+s for s in
            ('normal','huyu','huyu_jakenasi','ja-zi','natu','sailor')] for outcome in ('win','lose')},
        cards=motions)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    if parser.parse_args().write:
        (WORK/'ui/battle.json').write_text(json.dumps(frames(),indent=1)+'\n','utf8')
