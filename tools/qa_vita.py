"""Private QA session. Save original frames and an append-only controller log."""
from test_english import WORK, TITLE, Vita3K, stop, require
from pathlib import Path
from datetime import datetime
import os, sys, json, hashlib, time

profile=WORK/'emulator/qa-016'
run=WORK/'playtests/PCSG00829-20261229-1523'
exe=profile/'KboEnglish.exe'
v=Vita3K(18768,20)
def log(**fields):
    with (run/'route.jsonl').open('a',encoding='utf8') as out:
        print(json.dumps(dict(time=datetime.now().isoformat(),**fields)),file=out)
def identity():
    build=hashlib.sha256((profile/'KboText.dll').read_bytes()).hexdigest()[:12]
    return ('0.1.5' if build=='f92a7e4a554d' else '0.1.6')+'-'+build
def check():
    state=v.status()
    require(state['title_id']==TITLE and state['pid']==int((run/'pid').read_text()),'Wrong test process')
    return state
def capture(action):
    st=check()
    if not st['paused']:v.pause()
    st=check()
    p=run/'frames'/(datetime.now().strftime('%H%M%S%f')+'.png')
    v.screenshot(p)
    log(build=identity(),file=p.name,action=action,frame=st['frame'],pid=st['pid'])
    print(p.name,flush=True)
def drive(seq):
    for action in seq:
        check()
        if action!='snap':
            v.resume()
            for k in action.split():
                if k.isdecimal():v.wait_frames(int(k))
                else:
                    key,_,ms=k.partition(':')
                    v.press(*key.split('+'),ms=int(ms or '95'))
        capture(action)

if __name__=='__main__':
    cmd=sys.argv[1]
    config=(profile/'portable/config.yml').read_text(encoding='utf8')
    require('audio-volume: 0' in config.splitlines() and str(profile/'portable/fs') in config,'Check config')
    if cmd=='boot':
        print(exe,identity(),run,flush=True)
        if '--run' in sys.argv:
            os.environ['SDL_JOYSTICK_DIRECTINPUT']='0'
            p=v.start(TITLE,exe)
            try:
                (run/'pid').write_text(str(p.pid))
                v.wait_frames(85)
                capture('boot')
                p.wait()
            finally:stop(v,p)
    elif cmd=='stop':
        check()
        v.stop()
    else:drive(sys.argv[1:])
