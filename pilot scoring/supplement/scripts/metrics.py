"""Stage 4 + Before/After + judge agreement."""
import json,csv
from pathlib import Path
from collections import defaultdict,Counter
R=Path(__file__).parent; O=R/'out'
rd=lambda n:[json.loads(l) for l in (O/n).read_text().splitlines()]
raw=lambda s,e:json.loads((R/'raw'/s/f'{e}.json').read_text())
T=[('lesson_generation','Lesson Generation'),('grammar_generation','Grammar Generation'),('matching','Matching Exercises'),('gap_fill','Gap-Fill Exercises'),('logical_completion','Logical Completion'),('avatar_feedback','Avatar Feedback')]
ds=rd('dataset.jsonl'); rub={x['example_id']:x['rubrics'] for x in rd('rubrics_validated.jsonl')}; gen={x['example_id']:x['rubrics'] for x in rd('rubrics.jsonl')}
def wcsv(n,rows):
    with open(O/n,'w',newline='',encoding='utf-8-sig') as f: w=csv.DictWriter(f,rows[0].keys()); w.writeheader(); w.writerows(rows)
mean=lambda v:sum(v)/len(v) if v else None
rnd=lambda v,n=1:None if v is None else round(v,n)
sc=[]; ex=[]; S={}
for r in ds:
    e=r['example_id']; rec=raw('judge_main',e); ev={x['rubric_id']:x for x in rec['output']['evaluations']}
    sc.append(dict(example_id=e,task_type=r['task_type'],lesson_id=r['lesson_id'],judge_model=rec['model'][0],evaluations=[ev[q['rubric_id']] for q in rub[e]]))
    c=Counter(x['score'] for x in ev.values()); n=c[1]+c[0]; S[e]=100*c[1]/n if n else None
    ex.append(dict(example_id=e,task_type=r['task_type'],lesson_id=r['lesson_id'] or '',rubrics=len(ev),met=c[1],not_met=c[0],na=c['NA'],review=c['REVIEW'],score_pct=rnd(S[e])))
(O/'scored_rubrics.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in sc)); wcsv('example_scores.csv',ex)
out=[]
def row(level,name,rows,score):
    d=dict(level=level,name=name,samples=len(rows),rubrics=sum(x['rubrics'] for x in rows),met=sum(x['met'] for x in rows),not_met=sum(x['not_met'] for x in rows),na=sum(x['na'] for x in rows),review=sum(x['review'] for x in rows))
    d['na_review_share_pct']=rnd(100*(d['na']+d['review'])/d['rubrics']); d['score_pct']=rnd(score); d['pooled_pct']=rnd(100*d['met']/(d['met']+d['not_met'])); d['min_example_pct']=min((x['score_pct'] for x in rows if x['score_pct'] is not None),default=None)
    out.append(d); return d
cat={}
for t,n in T:
    rs=[x for x in ex if x['task_type']==t]; cat[t]=mean([S[x['example_id']] for x in rs if S[x['example_id']] is not None]); row('component',n,rs,cat[t])
row('overall','Overall (macro-average of six components)',ex,mean(list(cat.values())))
out[-1]['min_example_pct']=min(x['score_pct'] for x in ex)
for l in('L1_garden','L2_routine'):
    for t,n in T[:5]:
        rs=[x for x in ex if x['task_type']==t and x['lesson_id']==l]; row('component_by_lesson',f'{n} / {l}',rs,mean([S[x['example_id']] for x in rs]))
dim=defaultdict(Counter); dex=defaultdict(set)
for x in sc:
    for q in x['evaluations']: dim[q['dimension']][q['score']]+=1; dex[q['dimension']].add(x['example_id'])
for d,c in sorted(dim.items()):
    out.append(dict(level='dimension',name=d,samples=len(dex[d]),rubrics=sum(c.values()),met=c[1],not_met=c[0],na=c['NA'],review=c['REVIEW'],na_review_share_pct=rnd(100*(c['NA']+c['REVIEW'])/sum(c.values())),score_pct=rnd(100*c[1]/(c[1]+c[0])),pooled_pct=rnd(100*c[1]/(c[1]+c[0])),min_example_pct=None))
ori={q['rubric_id']:q['origin'] for v in rub.values() for q in v}
for o,nm in((True,'common fixed criteria'),(False,'individual criteria')):
    c=Counter(q['score'] for x in sc for q in x['evaluations'] if (ori[q['rubric_id']]=='common_fixed')==o)
    out.append(dict(level='rubric_origin',name=nm,samples=None,rubrics=sum(c.values()),met=c[1],not_met=c[0],na=c['NA'],review=c['REVIEW'],na_review_share_pct=rnd(100*(c['NA']+c['REVIEW'])/sum(c.values())),score_pct=rnd(100*c[1]/(c[1]+c[0])),pooled_pct=rnd(100*c[1]/(c[1]+c[0])),min_example_pct=None))
out.append(dict(level='count',name='Rubrics generated (before validation)',samples=73,rubrics=sum(map(len,gen.values())),met=None,not_met=None,na=None,review=None,na_review_share_pct=None,score_pct=None,pooled_pct=None,min_example_pct=None))
# before/after
ba=[]; B=defaultdict(lambda:defaultdict(Counter)); items=defaultdict(lambda:defaultdict(list))
for r in sorted(rd('before_after_dataset.jsonl'),key=lambda r:(r['component'],r['version']!='before',r['index'])):
    ev=raw('judge_ba',r['blind_id']); ba.append({**{k:r[k] for k in('blind_id','component','version','index','provenance')},'judge_model':ev['model'][0],'evaluations':ev['output']['evaluations']})
    by=defaultdict(Counter)
    for x in ev['output']['evaluations']:
        for comp in(r['component'],'both'): B[(comp,x['dimension'])][r['version']][x['score']]+=1
        B[(r['component'],'  '+x['rubric_id'].split('_')[-1])][r['version']][x['score']]+=1
(O/'before_after_scored.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in ba))
bt=[]; p=lambda c:100*c[1]/(c[1]+c[0]) if c[1]+c[0] else None
for (comp,d),v in B.items():
    b,a=p(v['before']),p(v['after']); bt.append(dict(component=comp,dimension=d.strip(),before_met=v['before'][1],before_valid=v['before'][1]+v['before'][0],before_pct=rnd(b),after_met=v['after'][1],after_valid=v['after'][1]+v['after'][0],after_pct=rnd(a),difference_pp=rnd(a-b) if None not in(a,b) else None,before_na_review=v['before']['NA']+v['before']['REVIEW'],after_na_review=v['after']['NA']+v['after']['REVIEW']))
bt.sort(key=lambda x:({'both':0,'gap_fill':1,'grammar':2}[x['component']],x['dimension'])); wcsv('before_after_metrics.csv',bt)
# agreement
pairs=[]; cat2=defaultdict(list); dis=[]
for x in sc:
    e2={q['rubric_id']:q for q in raw('judge2',x['example_id'])['output']['evaluations']}; c=Counter(q['score'] for q in e2.values())
    cat2[x['task_type']].append(100*c[1]/(c[1]+c[0]))
    for q in x['evaluations']:
        a,b=q['score'],e2[q['rubric_id']]['score']
        if a in(0,1) and b in(0,1): pairs.append((a,b))
        if a!=b: dis.append(dict(rubric_id=q['rubric_id'],judge1=a,judge2=b,j1=q['justification'],j2=e2[q['rubric_id']]['justification']))
n=len(pairs); po=sum(a==b for a,b in pairs)/n; pa=sum(a for a,_ in pairs)/n; pb=sum(b for _,b in pairs)/n; pe=pa*pb+(1-pa)*(1-pb)
K=Counter(pairs); zz=K[(0,0)]/(K[(0,0)]+K[(0,1)]+K[(1,0)])
agr=dict(pairs=n,agreement_pct=rnd(100*po),cohen_kappa=rnd((po-pe)/(1-pe),2),both_0=K[(0,0)],judge1_only_0=K[(0,1)],judge2_only_0=K[(1,0)],both_1=K[(1,1)],overlap_of_failures_pct=rnd(100*zz),judge2_component_scores={t:rnd(mean(v)) for t,v in cat2.items()},judge2_overall=rnd(mean([mean(v) for v in cat2.values()])))
(O/'judge_agreement.json').write_text(json.dumps(dict(summary=agr,disagreements=dis),ensure_ascii=False,indent=1))
wcsv('summary_metrics.csv',out)
for d in out: print(d['level'][:10],'|',d['name'],'|',d['samples'],d['rubrics'],'met',d['met'],'not',d['not_met'],'na',d['na'],'rev',d['review'],'|',d['score_pct'],d['pooled_pct'],d['min_example_pct'])
for b in bt: print(b['component'],b['dimension'],f"{b['before_met']}/{b['before_valid']}={b['before_pct']}",f"{b['after_met']}/{b['after_valid']}={b['after_pct']}",b['difference_pp'])
print(agr)
