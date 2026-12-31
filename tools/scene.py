"""Build only English C++ literals. The game supplies every other value at runtime."""
import argparse
import json
from itertools import combinations
from kbo import WORK, ROOT, require
ids = list(map(int, """287 278 268 270 266 276 261 213 198 295
313 224 167 160 177 215 199 155 253 164
302 249 240 221 207 245 235 209 310 187
226 202 304 194 222 168 306 214 204 290
264 154 225 211 200 158 206 178 208 241
237 217 247 205 231 161 182 169 251 185
184 238 191 172 203 173 165 233 193 219
166 175 206 243 180 189 179 151 312 196
258 183 212 169 150 153 156 170 157""".split()))
paired = {151,158,161,173,175,180,185,187,189,191,194,196,200,215,217,219,222,
          229,231,233,235,238,241,243,245,247,249,251,253,255,259,261,266,268,270,
          272,276,278,287,290,293,295,302,304,306,308,310}

# Prefer natural phrasing over perfectly equal line lengths.
breaks = {
    1: ["I never knew", "could be so"],
    7: ["and lots of", "at high school,"],
    26: ["high school", "I don't have"],
    52: ["I'm supposed", "but I can't"],
    56: ["of high school", "just for missing"],
}
def wrap(text, page):
    if page in breaks:
        for start in breaks[page]:
            text=text.replace(" "+start, "\n"+start, 1)
        return text.splitlines()
    words = text.split()
    for count in range(1, 4):
        candidates = []
        for cuts in combinations(range(1, len(words)), count-1):
            lines = [' '.join(words[a:b]) for a,b in zip((0,)+cuts,cuts+(len(words),))]
            if max(map(len,lines))>48:
                continue
            cost=sum((len(line)-len(text)/count)**2 for line in lines)
            for line in lines[:-1]:
                if line.endswith(('.', '!', '?')): cost-=185
                if line.endswith(','): cost-=80
                if line.split()[-1].lower() in ('the','a','an','my','in','at','to','of','your','our'):
                    cost+=110
            candidates.append((cost,lines))
        if candidates:
            return min(candidates)[1]
    raise ValueError(text)

def build():
    table = [None]*314
    rows = json.loads((WORK/'translation/en/apr04.en.json').read_text(encoding='utf8'))['rows']
    more=json.loads((WORK/'translation/en/apr04_end.en.json').read_text(encoding='utf8'))['rows']
    numbers=ids+[r['slot'] for r in more]
    for j,(idx,row) in enumerate(zip(numbers,rows+more,strict=True),1):
        require(row['id']==f'apr04.{j:03}', 'ID order changed')
        text=row['en'].replace('—','--')
        if idx==206: text='Yes...'
        require(text.isascii(),text)
        lines = wrap(text,j)
        require(len(lines)<=3 and max(map(len,lines))<=48 and ' '.join(lines)==text,text)
        value=r'\n'.join(lines)
        require(table[idx] in (None,value),f'Inconsistent shared ID {idx}')
        table[idx]=value
        if idx in paired or idx==226: table[idx+1]=text
        if idx==226: table[idx+2]=text
    table[289],table[297],table[300]='Schoolboy','Passerby','Hikaru'
    return table

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--write',action='store_true')
    args=p.parse_args()
    table=build()
    print(len(ids)+13,'pages',sum(x is not None for x in table),'entries')
    for i in [287,288,278,231,226,206]: print(i,table[i])
    if args.write:
        from school import generate
        (ROOT/'tools/scene.inc').write_text(generate(),encoding='utf8')

