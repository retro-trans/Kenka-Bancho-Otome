"""English lettering and line breaks for the three stages of a fight."""
import argparse
from itertools import combinations
import json
from dialogue_layout import read_json
from story_source import folder, store, Script

# Codes in the orb animation, in frame order. Frame 9 is a shortcut.
STYLES = ('otoko','ki','kaku','rei','waza','ikari','koi','tyou','wara')


def split(text, width, limit, max_lines):
    words = text.split()
    for n in range(1,max_lines+1):
        options = []
        for cuts in combinations(range(1,len(words)),n-1):
            fragments = [' '.join(words[a:b]) for a,b in zip((0,*cuts),(*cuts,len(words)))]
            widths = [width(s) for s in fragments]
            if max(widths) > limit:
                continue
            score = sum(w*w for w in widths)
            for part in fragments[:-1]:
                if part.endswith((',', '.', '?', '!')):
                    score -= 2500
                if part.split()[-1].lower() in ('a','the','my','to','your','in','it'):
                    score += 4000
            options.append((score,fragments))
        if options:
            return min(options)[1]
    raise ValueError('Shorten for battle display: '+text)


def lettering():
    # Use the wider face to reserve room. Dialog scripts request 32px for
    # both result strings. Their source widths are 800px and 300px.
    metrics = Script(next(store.glob('metrics_254179_7_30_254272.bin'))).root['code']
    def width(line):
        return int(sum(metrics[c]['width'] for c in line))
    replies = {}
    for row in read_json(folder/'reactions.en.json')['rows']:
        parts = split(row['en'], width, 278, 4)
        replies[str(row['slot'])] = parts
    cards = {}
    for index, style in enumerate(STYLES):
        source = 'set%d.en.json'%(index+1)
        phrases = read_json(folder/'taunts'/source)['rows']
        designs = []
        for row in phrases:
            shown = next(o for o in row['options'] if o['score']==1)
            a,b,c = shown['parts']
            # Keep all three clues intact. The right order must stay visible
            # on a one- or two-line card even when the input is randomized.
            options = [[a,b+' '+c],[a+' '+b,c]]
            lines = min(options, key=lambda lines:max(map(width,lines)))
            if width(' '.join(shown['parts']))<=332:
                lines = [' '.join(shown['parts'])]
            designs.append(dict(frame=row['index'], lines=lines))
        cards['tanka_serifu_'+style] = dict(source=source,style='glare.'+style,designs=designs)
    return dict(notes='Match the full card to the text motion at the indicated frame. Read the icon ID from the motion instead of assuming a fixed texture index. Use white text and keep the tilted band. Opponent replies use word breaks in a 300 x 200 box at 32px. Retain the four individual input labels in config015.',
                cards=cards,replies=replies)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    if parser.parse_args().write:
        data=lettering()
        print('Lettered cards',sum(len(x['designs'])for x in data['cards'].values()))
        print('Replies',len(data['replies']), 'max lines',max(map(len,data['replies'].values())))
        (folder/'battle_layout.en.json').write_text(json.dumps(data,indent=1)+'\n','utf8')
