"""Prepare a separate read-only script collector and navigate to a named Japanese source."""
from archive_layout import headers
from test_english import WORK,TITLE,Vita3K,stop,require,extract
import os,sys,argparse
profile=WORK/'emulator/source-jp'
store=WORK/'source/loaded'
app=profile/f'portable/fs/ux0/app/{TITLE}'
v=Vita3K(18772,30)
def check():
    state=v.status()
    require(state['title_id']==TITLE and state['pid']==int((store/'pid').read_text()),'wrong instance')
    return state

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('command')
    ap.add_argument('--write',action='store_true')
    args=ap.parse_args()
    config=(profile/'portable/config.yml').read_text(encoding='utf8')
    require('audio-volume: 0' in config.splitlines() and str(profile/'portable/fs') in config,'Wrong profile')
    extract((app/'sce_sys/param.sfo').read_bytes())
    if args.command=='manifest':
        data=[]
        for kind in ('scenario','script','config'):
            rows=headers(app/(kind+'_body.bin'))['candidates']
            data.extend(f"{r['declared_size']} {kind}{i+1:03}" for i,r in enumerate(rows))
            print(kind,len(rows),data[-len(rows):][:3])
        if args.write:
            store.mkdir(exist_ok=True)
            (store/'sizes.txt').write_text('\n'.join(data)+'\n')
        return
    if args.command in ('source','config'):
        print(profile,TITLE,store,flush=True)
        if not args.write:return
        require((profile/'KboText.dll').read_bytes()==(store/'KboText.dll').read_bytes(),'Collector not installed')
        if args.command=='config':
            (store/'route.txt').write_text('')
        os.environ['SDL_JOYSTICK_DIRECTINPUT']='0'
        p=v.start(TITLE,profile/'KboEnglish.exe')
        try:
            (store/'pid').write_text(str(p.pid))
            v.wait_frames(550)
            if args.command=='config':
                print('Japanese startup resources', [f.name for f in store.glob('config*.bin')],flush=True)
                return
            print(v.pause(),flush=True)
            p.wait()
        finally:stop(v,p)
        return
    check()
    if args.command=='stop':v.stop();return
    v.resume()
    for token in args.command.split():
        if token.isdigit():v.wait_frames(int(token))
        else:v.press(token,ms=55)
    v.pause()
    print(check()['frame'])
    v.screenshot(store/'position.png')

if __name__=='__main__':main()
