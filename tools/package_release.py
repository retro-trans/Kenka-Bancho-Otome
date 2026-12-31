"""Package the playtested build for release: a Vita3K folder without game or firmware, and its source."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED,ZipInfo
from kbo import ROOT,WORK,sha

SRC=WORK/'emulator/english-full'
UNITS=WORK/'emulator/english-build'
TEXT=ROOT/'docs/release'
FOLDERS=('data','icons','plugins','shaders-builtin','translations')
SOURCES=('build_english.py','english.hpp','english_full.cpp','english_labels.cpp','english_names.hpp','english_words.inc')
CHANGES={'audio-volume: 0':'audio-volume: 100','discord-rich-presence: true':'discord-rich-presence: false','enable-cheats: true':'enable-cheats: false',
    # An update would replace the modified emulator with the standard one.
    'check-for-updates-mode: 1':'check-for-updates-mode: 0'}

def config():
    """Portable settings the translation needs. Leave the game folder at its default inside this package."""
    out=[]
    changed=set()
    for line in (SRC/'portable/config.yml').read_text('utf8').splitlines():
        if line.startswith('pref-path:'):continue
        if line in CHANGES:changed.add(line);line=CHANGES[line]
        out.append(line)
    if changed!=set(CHANGES):raise ValueError(('Unexpected settings',set(CHANGES)-changed))
    for need in ('backend-renderer: Vulkan','memory-mapping: double-buffer'):
        if need not in out:raise ValueError(need)
    text='\n'.join(out)+'\n'
    if ':\\' in text or 'Users' in text:raise ValueError('Local path in settings')
    return text.encode('utf8')

def write_zip(path,top,items):
    """Same input, same bytes: sorted names and a fixed date."""
    with ZipFile(path,'w',ZIP_DEFLATED,compresslevel=9) as z:
        for name in sorted(items):
            info=ZipInfo(top+'/'+name,(2026,1,1,0,0,0));info.compress_type=ZIP_DEFLATED
            z.writestr(info,items[name],compresslevel=9)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--version',required=True)
    ap.add_argument('--build',required=True,help='Local version of the playtested build, such as 0.1.9')
    ap.add_argument('--write',action='store_true')
    a=ap.parse_args()
    manifest=json.loads((WORK/f'source/english-{a.build}.json').read_text())
    text=lambda f:(TEXT/f).read_text('utf8').replace('@VERSION@',a.version).replace('\n','\r\n').encode('utf8')
    app={}
    for k,h in manifest['files'].items():
        app[k]=(SRC/k).read_bytes()
        if sha(app[k])!=h:raise ValueError(k+' is not the playtested file')
    for f in SRC.glob('*.dll'):app.setdefault(f.name,f.read_bytes())
    for d in FOLDERS:
        for f in (SRC/d).rglob('*'):
            if f.is_file():app[f.relative_to(SRC).as_posix()]=f.read_bytes()
    app['portable/config.yml']=config()
    app['README.txt']=text('README.txt')
    for f in ('Setup.cmd','Play-English.cmd'):app[f]=text(f)
    app['licenses/LICENSES.txt']=text('LICENSES.txt')
    app['licenses/GPL-2.0.txt']=(ROOT/'LICENSE-GPL-2.0.txt').read_bytes()
    app['licenses/CC-BY-NC-4.0.txt']=(ROOT/'LICENSE-TEXT.txt').read_bytes()
    for f in (WORK/'source/licenses').glob('*.txt'):app['licenses/'+f.name]=f.read_bytes()
    src={'SOURCE.txt':text('SOURCE.txt'),'COPYING.txt':(ROOT/'LICENSE-GPL-2.0.txt').read_bytes()}
    for f in UNITS.glob('*.cpp'):
        data=f.read_text('utf8').replace(str(ROOT),'.').replace(ROOT.as_posix(),'.')
        if ':\\Repo' in data or ':/Repo' in data:raise ValueError('Local path in '+f.name)
        src['changed-units/'+f.name]=data.encode('utf8')
    for f in SOURCES:src['tools/'+f]=(ROOT/'tools'/f).read_bytes()
    name=f'Kenka-Bancho-Otome-English-v{a.version}'
    zips={name+'-Vita3K-Windows.zip':app,name+'-source.zip':src}
    for z,items in zips.items():print(z,len(items),'files',sum(map(len,items.values())),'bytes')
    if not a.write:return
    out=WORK/'output'/f'release-v{a.version}'
    out.mkdir(exist_ok=True)
    for z,items in zips.items():write_zip(out/z,name+('-source' if 'source' in z else ''),items)
    (out/f'README-v{a.version}.txt').write_bytes(app['README.txt'])
    info=dict(version=a.version,game='PCSG00829',game_version='01.00',platform='Vita3K, Windows x64',
        local_build=manifest['playtested'],emulator_commit='baf876a3ce3996eafa95e539369928e3dc0ca731',
        contains_game_files=False,contains_firmware=False,modified_files=manifest['files'],
        package_files={k:sha(v) for k,v in sorted(app.items())})
    (out/'BUILD-MANIFEST.json').write_text(json.dumps(info,indent=1)+'\n','utf8',newline='\n')
    sums=[f'{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.name}' for f in sorted(out.iterdir()) if f.name!='SHA256SUMS.txt']
    (out/'SHA256SUMS.txt').write_text('\n'.join(sums)+'\n','utf8',newline='\n')
    print('\n'.join(sums))

if __name__=='__main__':main()
