"""Local English type, alignment and ink for in-game menu and motion layers.

Use coordinates relative to the PSB icon, not the apparent screen position.
The renderer draws only after recognizing the original Vita texture.
"""
from pathlib import Path
import argparse
import json
from story_source import WORK, folder

ui = WORK/'ui'
def read(path):
    return json.loads(path.read_text('utf8'))


def label(text, box, color='ink', ground='clear', angle=0, align='center', weight='bold',outline='none'):
    return dict(text=text, box=box, color=color, ground=ground, angle=angle, align=align,
                weight=weight, outline=outline)


def glyphs(text):
    return (text.replace('{circle}', '○').replace('{cross}', '×')
            .replace('{square}', '□').replace('{triangle}', '△').replace('{mission}', 'M'))


def backdrop(key,box,angle,text):
    text=glyphs(text)
    if key=='extras.academy':
        return label(text,box,'gold','navy',angle)
    if key=='controls.title':
        return label(text,box,'ivory','black',angle)
    if key.startswith('controls.'):
        if key=='controls.back':return label(text,box,'white','black')
        if box[0]>700:return label(text,box,'white','blue')
        return label(text,box,'ink','amber',align='left')
    if key=='entry.surname':
        return label(text,box,'navy','around')
    if key=='entry.seal':
        return label(text.replace(' ','\n').upper(),box,'ivory','crimson')
    if key.startswith('entry.') and key!='entry.heading':
        # Rebuild the form's paper instead of covering it with a flat patch.
        return label(text,box,'bronze','around')
    if key in ('entry.heading','slots.load','slots.save'):
        return label(text,box,'ink',{'entry.heading':'coral','slots.load':'mist','slots.save':'sand'}[key],angle)
    if key=='map.controls':return label(text,box,'white','black')
    return label(text,box,'bronze','paper',angle)


def sprite(panel,code,key,text,w,h):
    whole=[0,0,w,h]
    text=glyphs(text)
    if panel=='title':
        if code<=8:
            if code%2:return [label(text,whole)]
            boxes={2:[46,2,177,49],4:[163,4,184,55],6:[1,1,166,49],8:[3,1,165,50]}
            return [label(text,boxes[code],'white','black',weight='heavy')]
        if code in (12,13,14,15,18,19):
            angle={6:-11,7:-24,9:-5}[code//2]
            bg={6:'lime',7:'butter',9:'lilac'}[code//2]
            return [label(text,[w//2-75,h//2-23,163,46],
                          'ink' if code%2 else 'gray',bg,angle,weight='heavy')]
        if code==20:return [label(text,[0,9,w-5,h-18],'gray','mist')]
        return [label(text,[12,9,w-24,h-20],'ink','mist')]
    if panel=='systemmenu':
        if code%2:
            return [label(text,[48,70,w-50,28],'black','yellow')]
        return [label(text,[0,0,w,h-6],'gold')]
    if panel=='dialog':
        if code in (2,5):return [label(text,[19,17,w-38,35],'ink','ice')]
        return [label(text,[0,0,w,h-5],'gold')]
    if panel=='config':
        if code in (2,4):return [label(text,[1,3,w-2,h-7],'ink','coral')]
        if code!=16:
            hint=key.startswith('help.')
            ink='ink' if hint or code in (36,38,40,42,44,46,48,50,52,54,56,58,63,65,67,69,71) else 'gold'
            if hint and len(text)>30 and h>34:
                i=min((i for i,c in enumerate(text) if c==' '),key=lambda i:abs(i-len(text)/2))
                text=text[:i]+'\n'+text[i+1:]
            return [label(text,whole,ink,align='left' if hint else 'center')]
    if panel in ('music','moviemode','replaymode','cgmode','config'):
        if w>=135:
            return [label(text,[7,39,118,38],'ink',dict(music='lilac',moviemode='lime',
                        cgmode='butter',replaymode='mist',config='ice')[panel],-45)]
        if h<30:return [label(text,whole,'gold')]
        selected=h>90
        if not selected and panel in ('cgmode','replaymode'):
            # Only the active tab is fully exposed. Clear the inactive ink.
            return [label('',[4,20,w-10,29],'ink','peach',7)]
        return [label(text,[4,42 if selected else 20,w-10,29],
                      'ink' if selected else 'gray','peach',7)]
    if panel=='map':
        if code in (38,56):return [label(text,[66,0,w-66,h],'bronze')]
        if code<=7:return [label(text,whole,'bronze')]
        focus=w>155
        return [label(text,[17,10 if focus else 8,w-45,33 if focus else 27],
                      'black' if focus else 'white','orange' if focus else 'black')]
    if panel=='backlog':return [label(text,whole,'white')]
    if panel in ('date','date_cutin'):
        return [label(text,whole,'white',outline='ink')]
    if panel=='autoskip':
        return [label(['> AUTO','>> SKIP READ','>> SKIP ALL'][code],whole,'yellow','black',-3,weight='heavy')]
    if panel=='kenka_action_serifu':
        return [label(text,whole,'rose' if code in (1,3,5,6) else 'ink',
                      weight='heavy',outline='white')]
    if panel=='gauge':
        return [label(text,whole,'white',outline='blue' if code==3 else 'rose')]
    if panel.startswith('battle_result_'):
        ink='gold' if '_win_' in panel else 'blue'
        return [label(text,whole,'white',outline=ink,weight='heavy')]
    if panel=='menchi_select':
        if code==0:return [label(text,[12,18,w-14,31],'sand','black')]
        return [label('',whole)]
    if panel=='tanka_menchi':
        return [label('Time left',[32,17,73,41],'bronze','sand',11),
                label('sec',[97,96,49,46],'bronze','sand',11)]
    if panel.startswith('menchi_select_'):
        return [label('',whole),label(text,[w//2-47,h//2-25,94,50],
                'white' if not code else 'black',outline='blue',weight='heavy')]
    if panel=='orb':
        return [label('',whole)] if w>145 else [label(text,whole,'ink',outline='ivory',weight='heavy')]
    raise ValueError((panel,code,key))


def items():
    terms=read(folder/'interface.en.json')['en']
    short=read(folder/'texture.en.json')['short']
    for panel,icons in read(ui/'texture_labels.json')['panels'].items():
        for code,entry in icons.items():
            key=entry['key']
            x,y,w,h=entry['rect']
            text=short.get(key,terms[key])
            yield panel,code,key,sprite(panel,int(code),key,text,w,h)
    for panel,icons in read(ui/'background_labels.json')['panels'].items():
        for code,rects in icons.items():
            for key,x,y,w,h,angle in rects:
                yield panel,code,key,[backdrop(key,[x,y,w,h],angle,terms[key])]
    yield 'menchi_select','0020','glare.punch',[label('',[210,321,550,223])]
    yield 'menchi_select','0016','glare.punch',[label(terms['glare.punch'],[352,137,255,90],'ink',weight='heavy',outline='ivory')]
    # The Latin keys run across the middle rule of the name sheet. The name is
    # printed in one piece, so the marks for four separate characters go too.
    yield 'name','0000','entry.rule',[label('',[385,202,11,262],'bronze','across')]
    for code in ('0003','0004'):yield 'name',code,'entry.mark',[label('',[0,0,42,6])]
    cards=read(folder/'battle_layout.en.json')['cards']
    for panel,info in read(ui/'battle.json')['cards'].items():
        by_frame={r['frame']:r['lines'] for r in cards[panel]['designs']}
        for code,slot in info['labels'].items():
            frame=slot['frame']
            x,y,w,h=slot['rect']
            yield panel,code,'taunt.'+str(frame),[label('\n'.join(by_frame[frame]),[0,0,w,h],
                    'white',angle=-5,weight='heavy',outline='ink')]


def lettering():
    panels={}
    for panel,code,key,labels in items():
        icon=panels.setdefault(panel,{}).setdefault(code,[])
        for item in labels:
            icon.append(dict(key=key,**item))
    return dict(game='PCSG00829',notes='Coordinates are relative to each sprite. A clear ground is for a standalone glyph. Inset boxes retain the remainder of a button or page. No original art or dialogue is embedded.',panels=panels)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--write',action='store_true')
    if p.parse_args().write:
        result=lettering()
        (folder/'lettering.en.json').write_text(json.dumps(result,ensure_ascii=False,indent=1)+'\n','utf8')
