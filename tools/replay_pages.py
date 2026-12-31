"""Record dialogue until a page stops advancing. Never choose an option."""
from qa_vita import *
from io import BytesIO
from pages import masks
import numpy as np
import argparse
args=argparse.ArgumentParser()
args.add_argument('label')
args.add_argument('count',type=int)
args.add_argument('--run',action='store_true')
a=args.parse_args()
assert a.label.isalnum() and check()['paused']
dest=run/a.label
assert not dest.exists()
prev=None
rows=[]
for j in range(a.count):
    start=time.monotonic()
    while True:
        raw=v.screenshot()
        glyph,mask=masks(BytesIO(raw))
        if glyph>=190 and mask.sum()>=8 and (prev is None or np.count_nonzero(prev^mask)>12):break
        if time.monotonic()-start>5 or not a.run or v.status()['paused']:
            if a.run:capture('inspect')
            raise SystemExit(f'No next prompt after {j} pages')
        time.sleep(.09)
    if not a.run:
        print(identity(),dest,'first page',glyph,mask.sum(),a.count)
        break
    if j==0:dest.mkdir()
    name=datetime.now().strftime('%H%M%S%f')+'.png'
    (run/'frames'/name).write_bytes(raw)
    log(build=identity(),file=name,action='page' if not j else 'CIRCLE:75 14 + wait for prompt',frame=check()['frame'],label=a.label,page=j+1)
    rows.append(dict(frame='../frames/'+name))
    (dest/'pages.json').write_text(json.dumps(rows))
    prev=mask
    if j+1==a.count:
        if not v.status()['paused']:v.pause()
        break
    if v.status()['paused']:v.resume()
    v.press('CIRCLE',ms=75)
    v.wait_frames(14)
