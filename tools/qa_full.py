"""Controller for a muted, private, persistent full-build QA profile."""
from test_english import WORK, TITLE, Vita3K, stop, require
from pathlib import Path
import sys,os,time,hashlib,json,shutil,re
from datetime import datetime
root=WORK/'emulator/qa-017'
run=WORK/'playtests/PCSG00829-20261231-1320'
v=Vita3K(18769,30)
pid=run/'pid'
log=run/'route.jsonl'
cmd=sys.argv[1]
def state():
    s=v.status()
    require(s['pid']==int(pid.read_text()) and s['title_id']==TITLE,'Unexpected instance')
    return s
def save(obj):
    with log.open('a',encoding='utf8') as out:
        print(json.dumps(obj),file=out)
def shot(action):
    if not state()['paused']:v.pause()
    st=state()
    f=run/'frames'/(datetime.now().strftime('%H%M%S%f')+'.png')
    v.screenshot(f)
    data=dict(action=action,file=f.name,build=(run/'current').read_text(),pid=st['pid'],frame=st['frame'],tick=st['vblank'])
    save(data)
    print(f.name,flush=True)
def identity():
    manifest=json.loads((WORK/'source/english-0.1.7.json').read_text())
    hashes={k:hashlib.sha256((root/k).read_bytes()).hexdigest() for k in manifest['files']}
    version='0.1.7' if hashes==manifest['files'] else '0.1.8'
    name=version+'-'+hashlib.sha256(json.dumps(hashes,sort_keys=True).encode()).hexdigest()[:12]
    (run/(name+'.json')).write_text(json.dumps(hashes,indent=1)+'\n')
    (run/'current').write_text(name)
    print(name,flush=True)
if cmd=='boot':
    config=(root/'portable/config.yml').read_text('utf8').splitlines()
    for line in ('audio-volume: 0','pref-path: '+str(root/'portable/fs'),'backend-renderer: Vulkan','memory-mapping: double-buffer'):
        require(line in config,line)
    require(not (root/'portable/fs/ux0/patch'/TITLE).exists(),'Check update')
    identity()
    os.environ['SDL_JOYSTICK_DIRECTINPUT']='0'
    p=v.start(TITLE,root/'KboEnglish.exe')
    try:
        pid.write_text(str(p.pid))
        v.wait_frames(95)
        shot('boot')
        p.wait()
    finally:
        stop(v,p)
        for f in ('portable/vita3k.log','kbo-local.log'):
            if (root/f).exists():shutil.copy2(root/f,run/(str(p.pid)+'-'+Path(f).name))
elif cmd=='stop':
    state()
    v.stop()
elif cmd=='status':print(state())
else:
    keys=dict(zip('cxtqsludabrh','CIRCLE CROSS TRIANGLE SQUARE START LEFT UP DOWN SELECT L R RIGHT'.split()))
    for action in sys.argv[1:]:
        st=state()
        if action!='snap':
            m=re.fullmatch(r'([a-z]|@\d+,\d+)?(?::(\d+),)?(\d+)',action)
            key,ms,ticks=m.groups()
            v.resume()
            if key:
                if key.startswith('@'):v.tap(*map(int,key[1:].split(',')),ms=int(ms or 65))
                else:v.press(keys[key],ms=int(ms or 55))
            if int(ticks):v.wait_frames(int(ticks))
        shot(action)
