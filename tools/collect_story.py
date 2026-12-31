"""Collect Japanese resources into the ignored source directory. No game testing or English patch.
Only with the disposable source-jp clone of the slot 02 checkpoint. Never use on a player's profile.
"""
from source_jp import *
from story_source import refs
from pathlib import Path
import time
from PIL import Image
from io import BytesIO
def todo(maps=False):
    r=refs()
    missing=[n for n in r if (r[n]['options'] if maps else r[n]['pages']) and not next(store.glob(n+'_*.bin'),None)]
    return missing
def move(seq):
    for tok in seq.split():
        if tok.isdecimal():v.wait_frames(int(tok),timeout=60)
        else:v.press(tok,ms=55)
def collect(targets):
    cfg=(profile/'portable/config.yml').read_text(encoding='utf8')
    require('audio-volume: 0' in cfg.splitlines() and str(profile/'portable/fs') in cfg,'Wrong profile')
    require(profile.name=='source-jp' and (profile/'KboText.dll').read_bytes()==(store/'KboText.dll').read_bytes(),'Source DLL missing')
    (store/'route.txt').write_text('1_04_04_07.ks\n'+'\n'.join(targets)+'\n')
    os.environ['SDL_JOYSTICK_DIRECTINPUT']='0'
    p=v.start(TITLE,profile/'KboEnglish.exe')
    try:
        (store/'pid').write_text(str(p.pid))
        v.wait_frames(550,timeout=75)
        deadline=time.monotonic()+65
        while check()['frame']<500:
            if time.monotonic()>deadline:raise TimeoutError('Japanese title loader')
            time.sleep(.1)
        frame=check()['frame']
        start=1150
        if targets[-1] in ('@last','@meter'):
            # Allow for longer shader and Japanese startup resource loads.
            rows=(store/'index.log').read_text().splitlines()
            actor=next((int(line.split()[0]) for line in reversed(rows) if 'scenario149_' in line),0)
            start+=min(500,max(0,actor-440))
        if frame<start:v.wait_frames(start-frame,timeout=75)
        if 'export-textures: true' in cfg.splitlines():
            move('START 295 START 210 DOWN 60 CIRCLE 180 RIGHT 65 CIRCLE 160 LEFT 70 CIRCLE 430')
        else:
            move('START 171 START 112 DOWN 32 CIRCLE 83 RIGHT 37 CIRCLE 78 LEFT 36 CIRCLE 270')
        v.pause()
        # Only follow the gym link from the known source save.
        im=Image.open(BytesIO(v.screenshot())).convert('RGB')
        pixels=im.crop((738,163,797,249)).get_flattened_data()
        if sum(r>225 and g>200 and b<70 for r,g,b in pixels)<200:
            (store/'position.png').write_bytes(v.screenshot())
            raise RuntimeError('Not at source entry')
        v.resume()
        move('CIRCLE 55 CIRCLE')
        if targets[-1] in ('@instructions','@months'):
            samples=store/'instructions'
            samples.mkdir(exist_ok=True)
            v.wait_frames(243,timeout=45)
            for i in range({5:10, 2:13}.get(len(targets),0),17):
                frame=check()['frame']
                data=v.screenshot()
                (samples/f'{p.pid}-{frame}.png').write_bytes(data)
                # Each page is an orange or paper-colored instruction panel.
                # Do not proceed to any non-instruction section if interrupted.
                im=Image.open(BytesIO(data)).convert('RGB')
                if i<16:
                    if i in (10,14,15) or targets[-1]=='@months':
                        if sum(r>210 and g>200 and b>185 for r,g,b in
                               im.crop((120,180,840,390)).get_flattened_data())<50000:
                            break
                    elif sum(r>215 and 105<g<230 and b<125 for r,g,b in im.get_flattened_data())<12000:
                        break
                    v.press('CIRCLE',ms=90)
                    v.wait_frames(78,timeout=30)
            return
        v.wait_frames(202,timeout=60)
        if targets[-1] in ('@sheets','@expressions','@cards','@prompts','@remaining','@reference','@last','@meter'):
            v.wait_frames(390,timeout=70)
            return
        if targets[-1]=='@glare':
            # Static Japanese selector and the associated labels only.
            v.wait_frames(410,timeout=70)
            check()
            (store/'selector.png').write_bytes(v.screenshot())
            return
        if targets==['1_04_04_08.ks','@tutorial']:
            # No tutorial or combat input. Only let the source tables load.
            v.wait_frames(410,timeout=70)
            print('Japanese battle tables', [p.name for p in store.glob('config01[56]*.bin')])
            return
        prev=-1
        for i in range(60):
            count=len(list(store.glob('*.ks_*.bin')))
            if prev==count:break
            prev=count
            time.sleep(1.7)
        print('Resource count',count,(store/'queue.log').read_text().splitlines()[-1])
    finally:
        stop(v,p)
if __name__=='__main__':
    op=argparse.ArgumentParser()
    op.add_argument('--batches',type=int,default=0)
    op.add_argument('--maps',action='store_true',help='Acquire selection files without dialogue')
    op.add_argument('--tutorial-source',action='store_true',help='Read original battle resource tables only')
    op.add_argument('--instructions',action='store_true',help='Read the illustrated Japanese instruction pages')
    op.add_argument('--missions',action='store_true',help='Read the last seven instruction pages')
    op.add_argument('--months',action='store_true',help='Read the four monthly mission cards in order')
    a=op.parse_args()
    if a.months:
        collect(['1_04_04_08.ks','@months'])
        sys.exit()
    if a.instructions or a.missions:
        collect(['1_04_04_03.ks','1_04_04_08.ks','1_04_05_01.ks','1_04_06_02.ks',
                 '2_05_10_01.ks','3_06_01_02.ks','4_07_05_03.ks','@instructions'][3 if a.missions else 0:])
        sys.exit()
    if a.tutorial_source:
        collect(['1_04_04_08.ks','@tutorial'])
        sys.exit()
    stalled=0
    for batch in range(a.batches+1):
        pending=todo(a.maps)
        print(len(pending),'scripts remaining',pending[:4],flush=True)
        if batch==a.batches or not pending:break
        for attempt in range(3):
            try:
                collect(pending)
                break
            except (RuntimeError,TimeoutError) as exc:
                if str(exc) not in ('Not at source entry','Display did not advance') or attempt==2:raise
                print('Source profile missed the map. Restarting cleanly.',flush=True)
        stalled=stalled+1 if todo(a.maps)==pending else 0
        if stalled>=3:break
