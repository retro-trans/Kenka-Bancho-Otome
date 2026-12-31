"""Letter the pictured examples as well as the explanation on each help page."""
from ui_lettering import label,read,ui,folder,glyphs


def lessons():
    ref=read(ui/'instructions.json')
    rows={v['asset']:v for v in read(folder/'instructions.en.json')['entries']}
    for name,row in rows.items():
        template=ref['assets'][name]['template']
        parts=ref['templates'][template]
        body=row['lines']
        detail=row.get('detail',{})
        out=[]
        def put(text,rect,bg='paper',fg='ink',angle=0,align='center',weight='bold'):
            x,y,w,h=rect
            if y<512:h=min(h,512-y)
            out.append(dict(key=name,**label(glyphs(text),[x,y,w,h],fg,bg,angle,align,weight)))
        ground='amber' if template=='battle' else 'paper'
        put(row['title'],parts['title'],'pink' if template=='mission' else ground,weight='heavy')
        if template=='routes':body=[detail['section'],'',*body]
        if body:
            put('\n'.join(body),parts['body'],ground)
        if template=='mission':
            put(detail['hint'].replace('{mission}','! icon'),parts['hint'])
        if template in ('map','chart'):
            source=rows['ev_kbo_a-1']['detail']
            def inset(text,rect,bg='black',fg='white'):
                x,y,w,h=rect
                if template=='chart':
                    x,y,w,h=round(50+(x-222)*.81),round(130+(y-94)*.81),round(w*.81),round(h*.81)
                put(text,[x,y,w,h],bg,fg)
            inset(source['month'],[227,111,59,36],'sand','bronze')
            for loc,box in zip(source['locations'],[[365,147,51,17],[462,176,55,17],[568,185,51,18],[399,226,59,16]],strict=True):
                inset(loc,box)
            inset(source['area'],[272,353,128,31],'paper','bronze')
            inset(source['buttons'],[632,370,106,16],'orange','white')
        if template=='chart':
            put(detail['chart'],[616,88,176,25])
            for x,key in [(506,'spark'),(604,'portrait'),(712,'yellow'),(816,'red')]:
                title=detail[key].replace(' ','\n')
                put(title,[x,186,92,177])
            for x,word in zip([609,652,716,759],detail['branches']*2,strict=True):
                put(word,[x,409,42,103])
                put('',[x,512,42,19])
        if template=='encounters':
            example=rows[detail['example']]
            put(example['title'],[196,191,122,21],'pink')
            put('\n'.join(example['lines']),[89,219,340,37])
            put(example['detail']['hint'].replace('{mission}','! icon'),[64,263,385,22])
            put(detail['choices'][0],[641,201,130,19],'orange')
            put(detail['choices'][1],[638,252,137,23],'black','white')
            for text,box in zip(detail['sections'],parts['sections'],strict=True):
                put('\n'.join([text['heading'],*text['lines']]),box,align='left')
            for x in (425,871):put('M / F',[x,121,38,35],'navy','white')
        if template=='routes':put('M / F',[648,121,37,36],'navy','white')
        if template=='stats':
            put(detail['speaker'],[354,277,98,20],'black','white')
            put(detail['line'],[345,300,183,20],'sand')
            put(' / '.join(detail['gauge']),[657,105,39,36],'navy','white')
        if template=='battle':
            n=name.removeprefix('ev_kbo_b-')
            if n=='1':
                for key,box in [('top',[334,83,78,71]),('top',[450,195,61,54]),
                                ('left',[234,244,80,69]),('right',[659,244,69,76]),
                                ('skip',[350,274,278,85]),('buttons',[629,344,98,16])]:
                    put(detail[key],box,'black','white')
            if n=='2-1':put(detail['taunt'],[269,157,403,124],'black','white',-11)
            if n=='2-2':
                for key,x,y in [('triangle',327,126),('circle',596,211),('square',324,282),('cross',581,305)]:
                    put(detail[key],[x-44,y-12,88,24],'white')
                put(detail['timer'],[656,92,41,18],'sand','bronze',12)
                put(detail['unit'],[689,133,25,20],'sand','bronze',12)
            if n=='2-3':put(detail['taunt'],[447,179,207,47],'white','ink',-10)
            if n=='2-4':put(detail['reply'],[282,148,157,59],'white')
            if n=='3-3':
                put('YOU',[259,102,152,152],'gold','white')
                put('WIN',[550,102,157,152],'gold','white')
            # The top corners preview the preceding and following lesson.
            # These small thumbnails also contain text. Label the previews
            # while keeping the foreground picture unobscured.
            order=['1','2-1','2-2','2-3','2-4','3-1','3-2','3-3']
            i=order.index(n)
            for adj,x in ((i-1,0),(i+1,729)):
                if 0<=adj<5:
                    caption=rows['ev_kbo_b-'+order[adj]]['title']
                    put(caption,[x,0,231,181],'navy','ivory')
        yield name,out
