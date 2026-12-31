"""Generate English lookup tables with explicit per-scene boundaries."""
from scene import build, wrap, ROOT, WORK, require
import json, argparse

def school():
    return json.loads((WORK/'translation/en/school.en.json').read_text(encoding='utf8'))

def render(s):
    table=[None]*s['count']
    def put(i,value):
        require(0<=i<len(table) and table[i] in (None,value) and value and value.isascii(),str((i,value)))
        require(not any(c in value for c in '[]{}$'),value)
        table[i]=value
    for row in s['rows']:
        lines=wrap(row['en'],0)
        require(' '.join(lines)==row['en'],row['en'])
        put(row['slot'],r'\n'.join(lines))
        if 'flat' in row:
            put(row['flat'],row['en'])
    for slot,label in s['labels'].items():
        require(len(label)<=14,label)
        put(int(slot),label)
    return table

def generate():
    first=dict(no=1,offset=0x1a4e7,head=632,size=14960,count=314,tag='0xe61045a0889e70eb')
    descriptors=[]
    arrays=[]
    for s in [first]+school():
        key='scene'+str(s['no'])
        table=build() if s is first else render(s)
        require(s['head']==2*len(table)+(4 if len(table)>255 else 3),'header mismatch')
        body=',\n'.join(json.dumps(x) if x else 'nullptr' for x in table)
        arrays.append('constexpr const char *'+key+'[] = {\n'+body+'\n};\n')
        descriptors.append('    { "%02d", %d, %d, %d, %d, %sULL, %s }'%(s['no'],s['offset'],s['head'],s['size'],len(table),s['tag'],key))
        print(key,sum(x is not None for x in table),'strings',table[s['rows'][0]['slot']] if s is not first else table[287])
    return ''.join(arrays)+'constexpr Translation translations[] = {\n'+',\n'.join(descriptors)+'\n};\n'

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--write',action='store_true')
    args=ap.parse_args()
    data=generate()
    if args.write:
        (ROOT/'tools/scene.inc').write_text(data,encoding='utf8')

