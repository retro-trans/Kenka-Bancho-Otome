"""Build English captions for the three local video streams. No media input or output."""
import argparse
import json
import struct
from story_source import folder


def cue(start,end,box,lines):
    return dict(start=start,end=end,box=box,lines=lines)


def opening(doc):
    # Frame anchors are the middle of a readable banner, not its first frame.
    for row in doc['credits']:
        mid=row['frame']
        left,right=(30,29) if mid>=1700 else (38,39)
        yield cue(mid-left,mid+right,[84,10,792,42],
                  [row['character']+'   /   '+row['voice']])
    yield cue(1494,1617,[90,408,780,112],doc['theme']['lines'])
    yield cue(2112,2268,[240,426,480,58],[doc['logo']['title']])


def group(rows,breaks,start,end,side):
    # Keep English in the black margins above and below the illustrations.
    # Preserve the moving original credits, especially provisional readings.
    x=430 if side=='left' else 22
    n=len(breaks)-1
    for j,(a,b) in enumerate(zip(breaks,breaks[1:])):
        text=[r[2] for r in rows[a:b]]
        if not 1<=len(text)<=10:raise ValueError((a,b))
        first=start+round(j*(end-start)/n)
        last=start+round((j+1)*(end-start)/n)
        split=(len(text)+1)//2
        yield cue(first,last,[x,4,504,120],text[:split])
        if text[split:]:
            yield cue(first,last,[x,420,504,120],text[split:])


def cues():
    intro,roll=[json.loads((folder/(k+'.en.json')).read_text('utf8')) for k in ('opening','credits')]
    rows=roll['common']
    groups=[
        (70,510,'left',[0,8,14,22]),
        (520,1272,'right',[22,27,34,41,49,55,62,70,78]),
        (1298,2100,'left',[78,87,96,105,113,122,132]),
        (2120,3356,'right',[132,138,147,155,161,170,178,184,192,200,205,210])]
    common=[c for t,u,side,ids in groups for c in group(rows,ids,t,u,side)]
    completion=list(group(roll['completion'],[0,7,15,23,29,38,45,54,59,65,71,77,86,96,101],3600,5682,'right'))
    completion.append(cue(6350,6530,[312,436,336,48],[roll['endCard']['en']]))
    return dict(game='PCSG00829',fps=[30000,1001],notes='Presentation frames, end exclusive. English credits accompany the original roll. Timing and romanization provisional.',
                movies={'opening.mp4':sorted(opening(intro),key=lambda c:c['start']),
                        'ending.mp4':common,'comped.mp4':common+completion})


def stage(path):
    doc=cues()
    out=bytearray(b'KBO829C1')
    for movie in ('opening.mp4','ending.mp4','comped.mp4'):
        rows=doc['movies'][movie]
        out.extend(struct.pack('<I',len(rows)))
        for r in rows:
            text='\n'.join(r['lines']).encode('utf-16-le')
            out.extend(struct.pack('<7I',r['start'],r['end'],*r['box'],len(text)//2))
            out.extend(text)
    path.write_bytes(out)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--write',action='store_true')
    if p.parse_args().write:
        (folder/'film_cues.en.json').write_text(json.dumps(cues(),indent=1)+'\n','utf8')
