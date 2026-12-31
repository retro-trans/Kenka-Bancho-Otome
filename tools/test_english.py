"""Drive a muted English smoke test in a private build profile."""
import argparse
import os
from pathlib import Path
import sys
from kbo import WORK, TITLE, extract, require

runtime = WORK/'emulator/english-test'
sys.path.insert(0, str(WORK/'emulator/vita3k'))
from vita3k_headless import Vita3K
from vita3k_states import stop

def drive(v, controls):
    for button in controls.split():
        if button.isdecimal():
            v.wait_frames(int(button))
        else:
            v.press(button, ms=110)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run',action='store_true')
    ap.add_argument('--port',type=int,default=18767)
    ap.add_argument('--name',default='smoke')
    args=ap.parse_args()
    exe=runtime/'KboEnglish.exe'
    config=(runtime/'portable/config.yml').read_text(encoding='utf-8')
    require('audio-volume: 0' in config.splitlines(), 'Mute the test profile first')
    extract((runtime/f'portable/fs/ux0/app/{TITLE}/sce_sys/param.sfo').read_bytes())
    require(args.name.isalnum(), 'Use a new alphanumeric name')
    out=WORK/'ui'/('PCSG00829-EN-'+args.name)
    route = ['380 CIRCLE 905 START 175','START 120 CIRCLE 180','START 55 LEFT 30 CIRCLE 815']
    print(exe,TITLE,route,out)
    if not args.run:
        return
    out.mkdir(exist_ok=False)
    os.environ['SDL_JOYSTICK_DIRECTINPUT']='0'
    v=Vita3K(args.port,20)
    proc=v.start(TITLE,exe)
    try:
        assert v.status()['title_id']==TITLE
        for i,part in enumerate(route):
            drive(v,part)
            v.screenshot(out/f'{i}.png')
            print(i,v.status(),flush=True)
        print(v.pause(),flush=True)
        proc.wait()
    finally:
        stop(v,proc)

if __name__=='__main__':
    main()
