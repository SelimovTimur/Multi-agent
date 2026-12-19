"""Deterministic metrics, no LLM. Usage: automated_metrics.py DATA_DIR REPO_DIR OUT_DIR"""
import json,re,csv,sys,unicodedata
from pathlib import Path
D,REPO,OUT=map(Path,sys.argv[1:4])
E=json.loads((D/'ml-evaluation-samples.json').read_text()); A=json.loads((D/'ml-acceptance-samples.json').read_text())
L1=E['full_lesson_before_grammar_reference']['cases']['garden']['lesson']; L2=A['finalize']['response']['lesson']
SRC1=re.search(r"GARDEN = '''(.*?)'''",(REPO/'llm_service/evals/run_quality.py').read_text(),re.S).group(1); SRC2=A['controlled-asr']['text']
def norm(s):
    """lower case, punctuation -> space, collapse spaces; Tatar letters are kept distinct (NFC, no folding)"""
    s=unicodedata.normalize('NFC',s).lower()
    return ' '.join(''.join(c if c.isalnum() else ' ' for c in s).split())
def contains(t,q): return f' {norm(q)} ' in f' {norm(t)} '
def sents(t): return {norm(x) for x in re.split(r'(?<=[.!?])\s+',t)}
rows=[]; det=[]
def add(m,scope,num,den,note='',table=False,unit='%'):
    v=round(100*num/den,1) if den else None
    rows.append(dict(metric=m,scope=scope,numerator=num,denominator=den,value=v,unit=unit,in_table_2=table,note=note)); return v
# 1 vocabulary grounding
tot=ok=oks=0
for n,L,src in(('L1_garden',L1,SRC1),('L2_routine',L2,SRC2)):
    t=L['refined_text']['text']; k=L['keywords']['items']
    a=[contains(t,x['phrase']) and contains(t,x['usage_example']) and contains(x['usage_example'],x['phrase']) for x in k]; b=[contains(src,x['phrase']) for x in k]
    det+=[dict(check='vocabulary vs original source',item=f"{n}/{x['id']}",text=x['phrase']) for x,y in zip(k,b) if not y]
    ok+=sum(a); oks+=sum(b); tot+=len(k)
add('Vocabulary Grounding','vs refined lesson text',ok,tot,'phrase and usage_example are verbatim in the lesson text, phrase occurs in usage_example',True)
add('Vocabulary Grounding','vs original source text',oks,tot,'phrase is verbatim in the text given to the pipeline')
# 2 structure
def mcq(q,kind):
    c=[x['text'] for x in q['choices']]; ids=[x['id'] for x in q['choices']]; e=[]
    if len(c)!=3: e.append('not 3 options')
    if len({norm(x) for x in c})!=len(c): e.append('duplicate options')
    if len(set(ids))!=len(ids) or ids.count(q['correct_choice_id'])!=1: e.append('key not among options')
    if not re.search('[а-яё]{3}',q['explanation_ru'].lower()): e.append('no Russian explanation')
    if kind=='gap' and len(re.findall(r'_{2,}',q['prompt']))!=1: e.append('not exactly one gap')
    if kind=='log' and not re.search(r'(\.\.\.|…)\s*$',q['prompt']): e.append('no open continuation')
    return e
items=[]
for n,L in(('L1_garden',L1),('L2_routine',L2)):
    kw={norm(x['phrase']):x['translation_ru'] for x in L['keywords']['items']}; m=L['exercises']['matching']['items']
    for x in m:
        e=[]
        if norm(x['phrase']) not in kw: e.append('phrase not in key expressions')
        elif norm(kw[norm(x['phrase'])])!=norm(x['translation_ru']): e.append('translation differs from key expressions')
        if sum(norm(y['phrase'])==norm(x['phrase']) for y in m)>1 or sum(norm(y['translation_ru'])==norm(x['translation_ru']) for y in m)>1: e.append('duplicate pair')
        items.append(('matching',n,x['id'],e))
    for key,k in(('gap_fill','gap'),('logical_completion','log')):
        qs=L['exercises'][key]['questions']
        for q in qs:
            e=mcq(q,k)
            if sum(norm(y['prompt'])==norm(q['prompt']) for y in qs)>1: e.append('duplicate question')
            items.append((key,n,q['id'],e))
for key in('matching','gap_fill','logical_completion'):
    s=[i for i in items if i[0]==key]; add('Structural Correctness',key,sum(not i[3] for i in s),len(s))
add('Structural Correctness','all 60 exercise items',sum(not i[3] for i in items),len(items),'3 distinct options, one valid key, Russian explanation, exactly one gap / open continuation, unique items, pairs equal to key expressions',True)
det+=[dict(check='structure',item=f'{i[1]}/{i[0]}/{i[2]}',text='; '.join(i[3])) for i in items if i[3]]
# 3 source sentence reconstruction: insert the key and compare with a source sentence
def rebuild(q,kind):
    c=next(x['text'] for x in q['choices'] if x['id']==q['correct_choice_id'])
    if kind=='gap': return re.sub(r'\s*_{2,}',c[1:],q['prompt']) if c.startswith('-') else re.sub(r'_{2,}',lambda _:c,q['prompt']) if not re.search(r'\w_{2,}',q['prompt']) else re.sub(r'_{2,}',lambda _:' '+c,q['prompt'])
    return re.sub(r'(\.\.\.|…)\s*$','',q['prompt']).rstrip()+' '+c
def recon(name,qs,text,kind,table=False):
    S=sents(text); ex=fr=0
    for q in qs:
        s=rebuild(q,kind); a=norm(s) in S; b=contains(text,s); ex+=a; fr+=b
        if not a: det.append(dict(check='sentence reconstruction: '+name,item=q['id'],text=s+('  [verbatim fragment]' if b else '')))
    return ex,fr,len(qs)
g1=recon('gap L1',L1['exercises']['gap_fill']['questions'],L1['refined_text']['text'],'gap'); g2=recon('gap L2',L2['exercises']['gap_fill']['questions'],L2['refined_text']['text'],'gap')
g3=recon('gap L2 after',A['corrected-gap']['result']['questions'],L2['refined_text']['text'],'gap')
l1=recon('logical L1',L1['exercises']['logical_completion']['questions'],L1['refined_text']['text'],'log'); l2=recon('logical L2',L2['exercises']['logical_completion']['questions'],L2['refined_text']['text'],'log')
add('Source Fidelity','gap-fill: exact source sentence reconstruction',g1[0]+g2[0],20,'stem with the key inserted equals a full source sentence',True)
add('Source Fidelity','gap-fill: sentence or verbatim fragment',g1[1]+g2[1],20)
add('Source Fidelity','gap-fill L1_garden',g1[0],10); add('Source Fidelity','gap-fill L2_routine (before)',g2[0],10); add('Source Fidelity','gap-fill L2_routine (after)',g3[0],10)
add('Source Fidelity','gap-fill L2_routine (after): sentence or verbatim fragment',g3[1],10)
add('Source Fidelity','logical completion: exact source sentence reconstruction',l1[0]+l2[0],20,'informational: paraphrase is allowed in this task')
# 4 grammar examples
def gr(name,bl,text):
    S=sents(text); ex=n=fr=0
    for b in bl:
        for x in b['examples']:
            n+=1; a=norm(x['target_text']) in S; f=contains(text,x['target_text']); ex+=a; fr+=f
            if not a: det.append(dict(check='grammar example fidelity: '+name,item=b['title_ru'],text=x['target_text']+('  [verbatim fragment]' if f else '')))
    return ex,fr,n
r1=gr('L1',L1['grammar']['blocks'],L1['refined_text']['text']); r2=gr('L2 before',L2['grammar']['blocks'],L2['refined_text']['text']); r3=gr('L2 after',A['corrected-grammar']['result']['blocks'],L2['refined_text']['text'])
add('Source Fidelity','grammar examples: sentence or verbatim fragment',r1[1]+r2[1],r1[2]+r2[2],'example target_text occurs verbatim in the lesson text',True)
add('Source Fidelity','grammar examples: full source sentence',r1[0]+r2[0],r1[2]+r2[2])
add('Source Fidelity','grammar examples L2_routine (before)',r2[1],r2[2]); add('Source Fidelity','grammar examples L2_routine (after)',r3[1],r3[2])
# 5-6 feedback
ds=[json.loads(l) for l in (OUT/'dataset.jsonl').read_text().splitlines()]
q_ok=q_n=t_ok=t_n=0
for r in ds:
    if r['task_type']!='avatar_feedback': continue
    st=[t for t in r['generator_input']['transcript'] if t['role']=='student']; hit=set()
    for q in re.findall(r'(?:Получилось|Стоит поправить): «(.+?)» —',r['candidate']['feedback_ru']):
        m=[t['turn'] for t in st if contains(t['content'],q)]; q_n+=1; q_ok+=bool(m); hit|=set(m)
        if not m: det.append(dict(check='feedback quotation',item=r['example_id'],text=q))
    t_ok+=len(hit); t_n+=len(st)
    det+=[dict(check='student turn without observation',item=r['example_id'],text=t['content']) for t in st if t['turn'] not in hit]
add('Feedback Grounding','quotations found verbatim in student turns',q_ok,q_n,'quoted fragments that open each observation',True)
add('Student Response Coverage','student turns with at least one quoted fragment',t_ok,t_n)
# 7 WER / CER
def lev(a,b):
    """returns S, D, I for reference a and hypothesis b"""
    n,m=len(a),len(b); d=[[(0,0,0,0)]*(m+1) for _ in range(n+1)]
    for i in range(1,n+1): d[i][0]=(i,0,i,0)
    for j in range(1,m+1): d[0][j]=(j,0,0,j)
    for i in range(1,n+1):
        for j in range(1,m+1):
            if a[i-1]==b[j-1]: d[i][j]=d[i-1][j-1]; continue
            s,x,y=d[i-1][j-1],d[i-1][j],d[i][j-1]
            d[i][j]=min((s[0]+1,s[1]+1,s[2],s[3]),(x[0]+1,x[1],x[2]+1,x[3]),(y[0]+1,y[1],y[2],y[3]+1))
    return d[n][m][1:]
def er(ref,hyp,name,scope,unit):
    s,dl,i=lev(ref,hyp); rows.append(dict(metric=name,scope=scope,numerator=s+dl+i,denominator=len(ref),value=round(100*(s+dl+i)/len(ref),2),unit='%',in_table_2=unit,note=f'S={s}, D={dl}, I={i}, N={len(ref)}; one synthesized recording (45.55 s)'))
rf,hy=norm(A['controlled_audio_source']),norm(A['controlled-asr']['text'])
er(rf.split(),hy.split(),'WER','controlled recording, normalized',True); er(list(rf),list(hy),'CER','controlled recording, normalized (spaces counted)',True)
er(A['controlled_audio_source'].split(),A['controlled-asr']['text'].split(),'WER','controlled recording, raw (case and punctuation kept)',False)
assert lev('a b c d'.split(),'a x c d e'.split())==(1,0,1) and lev('a b c'.split(),'a c'.split())==(0,1,0)
assert 'өй'!=norm('ой') and norm('Өй, һәм!')=='өй һәм'
with open(OUT/'automated_metrics.csv','w',newline='',encoding='utf-8-sig') as f:
    w=csv.DictWriter(f,rows[0].keys()); w.writeheader(); w.writerows(rows)
(OUT/'automated_details.json').write_text(json.dumps(det,ensure_ascii=False,indent=1))
for r in rows: print(r['metric'],'|',r['scope'],'|',f"{r['numerator']}/{r['denominator']}",r['value'],'|',r['note'][:70])
for d in det: print('  -',d['check'],'|',d['item'],'|',d['text'])
