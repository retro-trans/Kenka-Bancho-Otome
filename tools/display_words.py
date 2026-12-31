"""English labels for words that must keep their original value in the VM.

Use only the first sheet of each font. Match entire sequences of cell
rectangles, never isolated letters. Nothing is written into the guest.
"""
import argparse
from collections import Counter
import json
import struct
from loaded_script import Script,store
from english_sources import en,folder


def terms():
    names=en('defaults')['rows']
    raw=Script(next(store.glob('config006_*.bin'))).strings
    given,family=[raw[row['slot']] for row in names]
    first,last=[row['en'] for row in names]
    yield 'player',family+given,first+' '+last
    yield 'given',given,first
    yield 'family',family,last
    terms=en('interface')['en']
    # The confirmation is assembled from two centered dialog literals.
    literals=(store/'menu-literals.tsv').read_text('utf8').splitlines()
    for addr,key in [('8c3251fa','prompt.name_begin'),('8c32523c','prompt.name_end')]:
        jp=next(line.split('\t')[2] for line in literals if '\t'+addr+'\t' in line)
        yield key,jp.split('%C')[-1],terms[key].removeprefix('%C')
    yield 'twin',Script(next(store.glob('scenario149_*.bin'))).strings[159],'Hikaru'
    raw=Script(next(store.glob('config007_*.bin'))).strings
    for row in en('opponents')['rows']:
        yield 'battle.'+str(row['slot']),raw[row['slot']],row['en']


def plans():
    words=list(terms())
    for f in sorted(store.glob('metrics_*.bin')):
        table=Script(f).root
        size=table['maxWidth']
        if size<12:continue
        sheet=table['source'][0]
        cell=table['code']
        def rect(c):
            v=cell[c]
            return [int(v[k]) for k in ('x','y','w','h')]
        # Identify a face from the transparent gutters around its regular
        # cells and the presence of ink inside them. No font pixels shipped.
        sample=[rect(c) for c,v in cell.items() if not v['id'] and v['w']==size and v['h']>=size*.75]
        sample=sample[::max(1,len(sample)//120)][:120]
        bottom=max(v['y']+v['h'] for v in cell.values() if not v['id'])
        width=sheet['width']
        height=sheet['height']
        row={12:18,16:8,24:32,32:22,48:28}[size]
        x,y=1,bottom+1
        placements=[]
        for key,jp,text in words:
            if any(cell[c]['id'] for c in jp):continue
            w=round(row*(.46*len(text)+.4))
            if x+w>=width:
                x=1
                y+=row+2
            if y+row>height:
                if size in (12,24,32):raise ValueError(('Font overflow',f,size,key))
                break
            placements.append(dict(key=key,text=text,box=[x,y,w,row],cells=[rect(c) for c in jp]))
            x+=w+2
        yield dict(metrics=f.stem,size=size,width=width,height=height,sample=sample,
                   words=sorted(placements,key=lambda r:-len(r['cells'])))


def stage(path):
    faces=list(plans())
    out=bytearray(b'KBO829W1'+struct.pack('<I',len(faces)))
    for face in faces:
        out.extend(struct.pack('<5I',face['width'],face['height'],face['size'],
                               len(face['sample']),len(face['words'])))
        for rect in face['sample']:
            out.extend(struct.pack('<4H',*rect))
        for row in face['words']:
            text=row['text'].encode('utf-16-le')
            out.extend(struct.pack('<4H2I',*row['box'],len(text)//2,len(row['cells'])))
            out.extend(text)
            for rect in row['cells']:
                out.extend(struct.pack('<4H',*rect))
    path.write_bytes(out)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--write',action='store_true')
    if p.parse_args().write:
        faces=list(plans())
        summary=Counter(r['key'] for face in faces for r in face['words'])
        data=dict(game='PCSG00829',notes='Vulkan display-only words per font. Coordinates are for the original input glyphs and reserved blank areas. Keep the typed name, battle IDs and voiced name flag intact.',faces=faces)
        (folder/'display_words.en.json').write_text(json.dumps(data,indent=1)+'\n','utf8')
        print(len(faces),'font faces,',len(summary),'English labels')
