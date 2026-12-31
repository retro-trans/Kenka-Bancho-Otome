"""Identify menu layers at upload using original texture content, never guest addresses."""
import argparse
import json
import struct
import zlib
from collections import defaultdict
from loaded_script import store
from panel_index import index
from ui_lettering import read, folder, ui
from lesson_lettering import lessons
from loaded_script import array

# Names of motion resources that share shape or length with other PSBs.
keys = {
    'date':13925,'manual':3709,'name':14750,'orb':66806,
    'date_cutin':15316,'autoskip':6447,
    'kenka_action_serifu':38394,
    'menchi_select':32725,'tanka_menchi':42864,
    'battle_result_win_normal':25529,'battle_result_lose_normal':16185,
    **{'menchi_select_'+k:v for k,v in zip(
        ['otoko','waza','kaku','tyou','ikari','koi','wara','ki','rei'],
        [9046,10920,9507,8620,11492,9076,9325,9046,10920],strict=True)}
}


def source_for(name,base,cards):
    if name in cards:
        spec=cards[name]
        if name.endswith('_tyou'):
            return next(store.glob('sheet%016x_*.psb'%int(spec['tag'],16)),None)
        return next(store.glob('panel_%d_*.psb'%spec['offset']),None)
    if name in keys:
        n=keys[name]
        if name in ('kenka_action_serifu','date_cutin'):
            return next(store.glob('small*_%d_*.psb'%n),None)
        if name in ('menchi_select_ki','menchi_select_rei'):
            return next(store.glob('sheet*_%d_*.psb'%n),None)
        return next(store.glob('panel_%d_*.psb'%n),None) or next(store.glob('sheet*_%d_*.psb'%n),None)
    return store/base[name]['file']


def identity(blob,info):
    w,h=info['dims']
    offset,size=info['pixels']
    raw=memoryview(blob)[offset:offset+size]
    channels={'CI8_SW':1,'RGBA8_SW':4}[info['type']]
    if size!=w*h*channels or len(raw)!=size:
        raise ValueError('Unexpected texture shape')
    checksum=zlib.crc32(raw[:65536] if w>=512 and h>=512 and channels==1 else raw)
    if info['palette']:
        offset,size=info['palette']
        if size!=1024:raise ValueError('Unexpected palette')
        checksum=zlib.crc32(blob[offset:offset+size],checksum)
    return (w,h,channels,checksum)


def slots():
    base=read(store/'panels.json')
    cards=read(ui/'battle.json')['cards']
    panels=read(folder/'lettering.en.json')['panels']
    pending={}
    groups=defaultdict(dict)
    for panel,icons in panels.items():
        if panel=='gauge':
            # These two icons were identified from the original 64x64
            # exports. Use the renderer's full texture ID for them.
            source={'icons':read(ui/'texture_labels.json')['panels'][panel]}
        else:
            f=source_for(panel,base,cards)
            if f is None:
                pending[panel]=list(icons)
                continue
            source=index(f)
            blob=f.read_bytes()
        identities={}
        for code,labels in icons.items():
            info=source['icons'][code]
            x,y,w,h=info['rect']
            if 'renderer_id' in info:
                tag=64,64,0,int(info['renderer_id'],16)
            else:
                if info['src'] not in identities:
                    identities[info['src']]=identity(blob,info)
                tag=identities[info['src']]
            for label in labels:
                a,b,c,d=label['box']
                if min(a,b)<0 or c<1 or d<1 or a+c>w or b+d>h:
                    raise ValueError((panel,code,label['key'],label['box'],w,h))
                placement=dict(label,x=x+a,y=y+b,clip=[x,y,w,h])
                group=groups[tag]
                loc=x+a,y+b
                if loc in group:
                    other=group[loc]
                    if other['text']!=placement['text'] or other['color']!=placement['color']:
                        raise ValueError(('Shared artwork',panel,code,label['key'],other['key']))
                group[loc]=placement
    sheets={}
    for f in store.glob('s*_570_640_558080.psb'):
        blob=f.read_bytes()
        asset=blob[579:630].split(b'\0')[3].decode('ascii')
        sheets[asset]=blob
    for asset,labels in lessons():
        if asset not in sheets:
            pending[asset]=['page']
            continue
        blob=sheets[asset]
        end,lens,body=struct.unpack_from('<3I',blob,24)
        offsets,_=array(blob,end)
        sizes,_=array(blob,lens)
        if sizes!=[1024,32768,524288]:
            raise ValueError(asset)
        # The top 512 rows and the bottom 32 use a shared palette.
        for draw in labels:
            x,y,w,h=draw['box']
            i,top,rows=(1,512,32) if y>=512 else (2,0,512)
            tex=dict(type='CI8_SW',dims=[1024,rows],palette=[body+offsets[0],1024],
                     pixels=[body+offsets[i],sizes[i]])
            tag=identity(blob,tex)
            groups[tag][x,y-top]=dict(draw,x=x,y=y-top,clip=[0,0,960,rows])
    # Minowa uses a separate RGBA atlas, identified at the Vulkan upload.
    terms=read(folder/'interface.en.json')['en']
    for key,x,y,w,h in [('opening',532,5,322,99),('guard',12,550,450,112),('finish',12,678,628,108)]:
        group=groups[1024,1024,4,0xd7544294]
        key='minowa.'+key
        group[x,y]=dict(key=key,text=terms[key],box=[x,y,w,h],x=x,y=y,clip=[x,y,w,h],
                        angle=0,color='black',ground='orange',outline='yellow',align='left',weight='heavy')
    return groups,pending


def inventory():
    groups,pending=slots()
    return dict(game='PCSG00829',notes='Original pixels (first 64 KiB for large indexed sheets) and palette or native renderer ID (channels 0). Identical textures share labels. Missing local references are listed under pending.',
        pending=pending, textures=[dict(width=w,height=h,channels=c,labels=list(labels.values()),
                                     **{'crc32' if c else 'renderer_id':hex(crc)})
            for (w,h,c,crc),labels in sorted(groups.items())])


def stage(path):
    # Store only coordinates, English lettering and colors. The game
    # provides its own texture at the time the renderer uploads it.
    palette=dict(ink=0x211917,black=0x100f0f,white=0xffffff,gray=0x656161,
        ivory=0xfff8e7,bronze=0x885826,gold=0xc3924e,navy=0x142536,
        blue=0x004a92,rose=0xa40048,paper=0xf4eee4,coral=0xf68963,
        mist=0xd4deee,sand=0xf3d9ab,yellow=0xffc34e,orange=0xffa100,
        ice=0xb8e6ee,peach=0xf9cfaf,amber=0xffb442,pink=0xf69ec7,
        butter=0xf5e99d,lime=0xc9df8c,lilac=0xe4bbd9,clear=0xffffffff,none=0xffffffff,
        crimson=0xc3161e,across=0xfffffffe,around=0xfffffffd)
    data=inventory()
    records=data['textures']
    if data['pending']:
        raise ValueError(('Missing source artwork',data['pending']))
    out=bytearray(b'KBO829L2'+struct.pack('<I',len(records)))
    for item in records:
        out.extend(struct.pack('<IIIQI',item['width'],item['height'],item['channels'],
                               int(item['crc32' if item['channels'] else 'renderer_id'],16),len(item['labels'])))
        for t in item['labels']:
            text=t['text'].encode('utf-16-le')
            out.extend(struct.pack('<8Ii6I',*t['clip'],t['x'],t['y'],*t['box'][2:],
                       t['angle'],palette[t['color']],palette[t['ground']],palette[t['outline']],
                       int(t['align']=='left'),int(t['weight']=='heavy'),len(text)//2))
            out.extend(text)
    path.write_bytes(out)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--write',action='store_true')
    if ap.parse_args().write:
        out=inventory()
        (folder/'textures.en.json').write_text(json.dumps(out,ensure_ascii=False,indent=1)+'\n','utf8')
        print('Local texture references',len(out['textures']),'pending',list(out['pending']))
