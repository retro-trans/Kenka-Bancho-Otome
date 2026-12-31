"""Prepare language-only records in story order. No game execution, patch or output build."""
import argparse, json, hashlib, re
from collections import Counter
from loaded_script import load,Text,WORK,Script,store
folder=WORK/'translation/en'
def fnv(data):
    value=14695981039346656037
    for b in data:value=((value^b)*1099511628211)&0xffffffffffffffff
    return hex(value)
def desc(s):
    return dict(offset=s.pos,head=s.head,size=s.size,count=len(s.strings),
                tag=fnv(s.d[s.pos:]),source_sha256=hashlib.sha256(s.d).hexdigest())
def readings(s):
    for sc in s.root['scenes']:
        for seq,t in enumerate(sc.get('texts') or [],1):
            yield sc['label'],seq,t
def refs():
    master=load(316)
    indices={}
    for x in master.root['list']:
        entry=indices.setdefault(x['storage'],dict(pages=0,blocks=0,options=[]))
        entry['pages']+=x['textCount']
        entry['blocks']+=1
        if x['selects']:
            entry['options'].append(dict(label=x['target'],slots=[a['text'].idx for a in x['selects']]))
    return indices
def script(s,english,cast):
    name=s.root['name']
    parts=refs()
    assert len(english)==parts[name]['pages'],(name,len(english),parts[name]['pages'])
    result=dict(name=name,**desc(s),labels={},rows=[])
    for (label,seq,t),en in zip(readings(s),english,strict=True):
        speaker=t[0]
        if speaker and speaker not in ('player','player?'):
            if speaker not in cast:raise ValueError('Unknown speaker '+speaker)
            result['labels'][str(speaker.idx)]=cast[speaker]
        row=dict(id=f'{label[1:]}.{seq:03}',speaker=getattr(speaker,'idx',None),slot=t[2].idx,en=en)
        if not t[2].strip():
            if en.strip():raise ValueError('Expected a silent page at '+row['id'])
            row['en']=''
            row['keep_blank']=True
        elif not en.strip():
            raise ValueError('Missing English at '+row['id'])
        if isinstance(t[1],Text) and t[1]:
            row['display']=t[1].idx
            result['labels'][str(t[1].idx)]=cast[t[1]]
        tokens=re.findall(r'\$\w+\(\);',t[2])
        if tokens!=re.findall(r'\$\w+\(\);',en):raise ValueError('Name expression missing at '+row['id'])
        for col,key in [(7,'flat'),(8,'reading')]:
            if len(t)>col and isinstance(t[col],Text) and t[col].idx not in (row['slot'],row.get('flat')):
                row[key]=t[col].idx
                if tokens:
                    variant=en
                    for token in tokens:
                        expression='${'+token[1:-1]+'}'
                        if expression not in t[col]:raise ValueError('Check history name format at '+row['id'])
                        variant=variant.replace(token,expression)
                    row[key+'_en']=variant
        result['rows'].append(row)
    return result
def save(dest,obj,write):
    data=json.dumps(obj,ensure_ascii=False,indent=2)+'\n'
    print('Preview',dest.name,len(data),data[:490])
    if write:
        dest.parent.mkdir(exist_ok=True,parents=True)
        if dest.exists() and dest.read_text(encoding='utf8')!=data:raise FileExistsError(dest)
        dest.write_text(data,encoding='utf8')
def report(write=False):
    parts=refs()
    print(len(parts),'scripts',sum(x['pages'] for x in parts.values()),'pages')
    print(sum(len(row['slots']) for x in parts.values() for row in x['options']),'options')
    save(WORK/'source/story_index.json',parts,write)
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    parser.add_argument('--scene',type=int)
    parser.add_argument('--choices',action='store_true')
    a=parser.parse_args()
    if a.scene:
        for j,(label,seq,t) in enumerate(readings(load(a.scene)),1):
            print(j,label,seq,t[0],t[2])
    elif a.choices:
        master=load(316)
        for i in sorted({i for part in refs().values() for row in part['options'] for i in row['slots']}):
            print(i,master.strings[i])
    else:report(a.write)
