"""Refresh English translation counts from the scenario index and language files."""
from story_source import *
from collections import defaultdict
def inventory():
    data=refs()
    capture={f.name.split('.ks_')[0]+'.ks' for f in store.glob('*.ks_*.bin')}
    previous={'1_04_04_01.ks':sum(len(json.loads((folder/f).read_text(encoding='utf8'))['rows']) for f in ('apr04.en.json','apr04_end.en.json'))}
    for t in json.loads((folder/'school.en.json').read_text(encoding='utf8')):
        previous[f"1_04_04_{t['no']:02}.ks"]=len(t['rows'])
    for name,info in data.items():
        path=folder/'story'/(name[:-3]+'.en.json')
        rows=json.loads(path.read_text(encoding='utf8'))['rows'] if path.exists() else []
        rendered=previous.get(name,0)
        draft=sum(bool(x.get('en','').strip()) or x.get('keep_blank') is True for x in rows)
        yield dict(script=name,pages=info['pages'],source=name in capture,english=rendered+draft,in_game=rendered,
                   choices=sum(len(row['slots']) for row in info['options']),
                   branches=info['blocks'])
def write_report(out):
    rows=list(inventory())
    groups=defaultdict(list)
    for item in rows:groups[item['script'].split('_')[0]].append(item)
    table=['# English scenario inventory','','The story index includes alternate endings, repeated lines, and name variants. Pages are counted once per script occurrence. Choices and battle result labels are separate. The English column includes drafts, the playable text and preserved blank pages where the original has no words. Recorded in game refers only to the 0.1.6 build.','',
           '| Script group | Pages | Source collected | English | Recorded in game |','| --- | ---: | ---: | ---: | ---: |']
    labels={'1':'April','2':'May','3':'June','4':'July','5':'August','kai0':'Conversation openings','kai1':'Conversations','kobe':'Character events','miss':'Challenges','houo':'Houoh','toto':'Totomaru','konp':'Konparu','kira':'Kira','mira':'Mirako','sinario':'Flow control'}
    for key,items in [*groups.items(),('Total',rows)]:
        numbers=[sum(item[q] for item in items) for q in ['pages','english','in_game']]
        collected=sum(x['pages'] for x in items if x['source'])
        table.append(f"| {labels.get(key,key)} | {numbers[0]:,} | {collected:,} | {numbers[1]:,} | {numbers[2]:,} |")
    choices=json.loads((folder/'choices.en.json').read_text(encoding='utf8'))['rows']
    table.extend(['',f"The complete story index has {len(rows)} scripts. Of these, {sum(x['pages']>0 for x in rows)} contain dialogue. There are {len(choices)} English label drafts for {sum(x['choices'] for x in rows):,} selection entries. Some are internal branch outcomes. Dialogue choices need a context pass against the corresponding scene.",'',
        'The source column counts matched local files by the page totals in the index. It does not measure translation quality or rendering. Map-only files with zero pages are included below. For the other game surfaces see [coverage](coverage.md).','',
        '| Script | Pages | Source file | English | Selection entries |','| --- | ---: | --- | ---: | ---: |'])
    for i in rows:
        k=i['script'][:-3]
        path=folder/'story'/(k+'.en.json')
        label=f"[{k}](../work/translation/en/story/{path.name})" if path.is_file() else k
        table.append(f"| {label} | {i['pages']} | {'yes' if i['source'] else 'pending'} | {i['english']} | {i['choices']} |")
    print(table[6],table[5+len(groups)],table[6+len(groups)])
    if out:out.write_text('\n'.join(table)+'\n',encoding='utf8')
if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('--write',action='store_true')
    write_report(WORK.parent/'docs/story.md' if a.parse_args().write else None)
