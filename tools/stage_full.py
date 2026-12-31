"""Prepare the private PCSG00829 0.1.7 profile and launcher without running it."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
from zipfile import ZipFile
from kbo import ROOT, WORK, TITLE, sha

profiles=WORK/'emulator'
old=profiles/'english-test'
stage=profiles/'english-build'
new=profiles/'english-full'
output=WORK/'output'
files=['KboEnglish.exe','KboText.dll','KboEnglish.dat','KboWords.dat','KboLettering.dat','KboCredits.dat','KboNames.dat']
launcher='Play-English-0.1.7.cmd'
former='Play-English-0.1.6.cmd'


def profile(write):
    print('Copy runtime and private portable filesystem from',old,'to',new)
    print('Include English manual pages 002-012 in the new profile only')
    if new.exists():
        raise FileExistsError('Refusing to replace an existing profile or saves')
    config=(old/'portable/config.yml').read_text('utf8')
    path='pref-path: '+str(old/'portable/fs')
    if config.count(path)!=1 or 'audio-volume: 0' not in config.splitlines():
        raise ValueError('Unexpected profile paths or volume')
    if not write:return
    new.mkdir()
    for src in old.glob('*.dll'):
        if src.name!='KboText.dll':shutil.copy2(src,new/src.name)
    for name in ('data','icons','plugins','shaders-builtin','translations','portable/fs'):
        shutil.copytree(old/name,new/name)
    (new/'portable/config.yml').write_text(config.replace(path,'pref-path: '+str(new/'portable/fs')),'utf8')
    app=new/'portable/fs/ux0/app'/TITLE
    with ZipFile(output/'PCSG00829-Manual-EN-0.1.5.zip') as z:
        for i in range(2,13):
            name=f'sce_sys/manual/{i:03}.png'
            data=z.read(name)
            if len(data)>(app/name).stat().st_size:raise ValueError(name)
            (app/name).write_bytes(data)


def deploy(write,delta,exe):
    print('Stage',', '.join(files),'from',stage,'in',new)
    print('Executable input',exe)
    print('Store reverse deltas of',former,'KboEnglish.exe and KboText.dll')
    print('Replace the launcher in work/output with',launcher)
    if not write:return
    if not delta or not delta.is_file():raise ValueError('Specify a local xdelta3 executable')
    if not (new/'portable/fs/ux0/app'/TITLE/'eboot.bin').is_file():
        raise ValueError('Prepare the private profile first')
    if (output/launcher).exists() or not (output/former).exists():raise FileExistsError(launcher)
    if exe not in ('KboEnglish.exe','KboLocal.exe'):raise ValueError(exe)
    for name in files:
        src=stage/(exe if name=='KboEnglish.exe' else name)
        if not src.stat().st_size:raise ValueError(name)
        shutil.copy2(src,new/name)
    cmd=(ROOT/'tools/Play-English.cmd').read_text('ascii')
    (stage/launcher).write_bytes(cmd.replace('\n','\r\n').encode('ascii'))
    archive={}
    for source,prior,name in [(stage/launcher,output/former,former),
                              (new/files[0],old/files[0],'KboEnglish-0.1.6.exe'),
                              (new/files[1],old/files[1],'KboText-0.1.6.dll')]:
        dest=output/(name+'.xdelta')
        if dest.exists():raise FileExistsError(dest)
        subprocess.run([str(delta),'-e','-s',str(source),str(prior),str(dest)],check=True)
        archive[dest.name]=dict(source=source.name,target=prior.name,sha256=sha(prior.read_bytes()))
    log=dict(version='0.1.7',game=TITLE,profile=new.name,files={k:sha((new/k).read_bytes()) for k in files},
             launcher=launcher,previous=archive,playtested=False)
    (WORK/'source/english-0.1.7.json').write_text(json.dumps(log,indent=2)+'\n','utf8')
    shutil.copy2(stage/launcher,output/launcher)
    # Retain the old launcher privately with its runtime and saves.
    shutil.copy2(output/former,old/former)
    (output/former).unlink()


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--write',action='store_true')
    ap.add_argument('--profile',action='store_true')
    ap.add_argument('--deploy',action='store_true')
    ap.add_argument('--delta',type=Path)
    ap.add_argument('--exe',default='KboEnglish.exe')
    args=ap.parse_args()
    if args.profile:profile(args.write)
    if args.deploy:deploy(args.write,args.delta,args.exe)
