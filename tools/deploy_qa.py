"""Promote a fingerprinted, playtested profile. Never copy its saves."""
from stage_full import WORK,ROOT,files,TITLE,output,new,sha
from pathlib import Path
import argparse,json,subprocess,tempfile,shutil


def promote(run,delta,write,version,prior_version,profile):
    src=WORK/'emulator'/profile
    build=(run/'current').read_text('ascii').strip()
    before=json.loads((WORK/f'source/english-{prior_version}.json').read_text())
    after=json.loads((run/(build+'.json')).read_text())
    assert build.startswith(version+'-') and set(after)==set(files)
    assert any(v['build']==build and v['result']=='verified'
               for v in json.loads((run/'screenshots.json').read_text('utf8')))
    for folder,hashes in [(src,after),(new,before['files'])]:
        for k in hashes:
            if sha((folder/k).read_bytes())!=hashes[k]:raise ValueError((folder,k))
    launcher=f'Play-English-{version}.cmd'
    former=output/before['launcher']
    if (output/launcher).exists() or not former.is_file():raise ValueError('Check launchers')
    print('Promote',build,'to',new)
    if not write:return
    with tempfile.TemporaryDirectory(dir=WORK/'emulator') as temp:
        temp=Path(temp)
        (temp/launcher).write_bytes((ROOT/'tools/Play-English.cmd').read_text('ascii').replace('\n','\r\n').encode('ascii'))
        pairs=[(temp/launcher,former,former.name)]
        for k in files:
            if k not in before['files'] or before['files'][k]==after[k]:continue
            p=Path(k)
            pairs.append((src/k,new/k,p.stem+f'-{prior_version}'+p.suffix))
        archive={}
        for source,prior,name in pairs:
            patch=temp/(name+'.xdelta')
            if (output/patch.name).exists():raise FileExistsError(patch.name)
            subprocess.run([delta,'-e','-s',source,prior,patch],check=True)
            subprocess.run([delta,'-d','-s',source,patch,temp/name],check=True)
            if (temp/name).read_bytes()!=prior.read_bytes():raise ValueError(name)
            archive[patch.name]=dict(source=source.name,target=prior.name,sha256=sha(prior.read_bytes()))
            print('Recovered',prior.name)
        for k in archive:shutil.copy2(temp/k,output/k)
        for source,prior,_ in pairs[1:]:shutil.copy2(source,prior)
        for k in files:                     # files this version adds
            if k not in before['files']:shutil.copy2(src/k,new/k)
        shutil.copy2(temp/launcher,output/launcher)
        for k in files:
            if sha((new/k).read_bytes())!=after[k]:raise ValueError(k)
        subprocess.run([str(output/launcher),'--check'],check=True)
        manifest=dict(version=version,game=TITLE,profile=new.name,files=after,launcher=launcher,
                      previous=archive,playtested=build,report=str(run/'report.md'))
        (WORK/f'source/english-{version}.json').write_text(json.dumps(manifest,indent=2)+'\n','utf8')
        former.unlink()


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('run',type=Path)
    ap.add_argument('--delta',type=Path,required=True)
    ap.add_argument('--write',action='store_true')
    ap.add_argument('--version',required=True)
    ap.add_argument('--prior',required=True,help='Version now in english-full')
    ap.add_argument('--profile',required=True,help='Playtested folder in work/emulator')
    args=ap.parse_args()
    promote(args.run,args.delta,args.write,args.version,args.prior,args.profile)
