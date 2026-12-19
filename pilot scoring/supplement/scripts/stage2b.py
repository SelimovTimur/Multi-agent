import json
from pathlib import Path
from collections import Counter,defaultdict
from run_llm import run
from common_criteria import MCQ
R=Path(__file__).parent
rd=lambda n:[json.loads(l) for l in (R/'out'/n).read_text().splitlines()]
rows={r['example_id']:r for r in rd('dataset.jsonl')}; V=rd('rubrics_validated_draft.jsonl')
LIM=dict(lesson_generation=15,grammar_generation=10,matching=5,gap_fill=4,logical_completion=4,avatar_feedback=10)
B=dict(lesson_generation=1,grammar_generation=2,matching=5,gap_fill=4,logical_completion=4,avatar_feedback=3)
ind={x['example_id']:[q for q in x['rubrics'] if q['origin']!='common_fixed'] for x in V}
g=defaultdict(list)
for x in V: g[(x['task_type'],rows[x['example_id']]['lesson_id'])].append(x['example_id'])
jobs=[]
for (t,l),es in g.items():
    for i in range(0,len(es),B[t]):
        b=es[i:i+B[t]]
        pl=dict(task_type=t,task_requirements=rows[b[0]]['task_requirements'],max_individual_rubrics=LIM[t])
        if t in('gap_fill','logical_completion'): pl['fixed_common_criteria']=[c['criterion'] for c in MCQ]
        pl['examples']=[dict(example_id=e,**rows[e]['generator_input'],rubrics=[{k:q[k] for k in('rubric_id','dimension','criterion','pass_condition','fail_condition')} for q in ind[e]]) for e in b]
        def ch(o,b=b,t=t):
            got={x['example_id']:x for x in o['examples']}; assert set(got)==set(b),'examples mismatch'
            for e in b:
                ids={q['rubric_id'] for q in ind[e]}; dr=[d['rubric_id'] for d in got[e]['drop']]
                assert set(dr)<=ids and len(dr)==len(set(dr)),f'{e}: unknown or repeated rubric_id'
                left=len(ids)-len(dr); assert 2<=left<=LIM[t],f'{e}: {left} rubrics remain, allowed 2..{LIM[t]}'
        jobs.append((b[0]+'_'+b[-1],pl,ch))
res=run('consolidate',jobs,'rubric_consolidation_system.txt','claude-opus-5-5','low',workers=12)
assert all(res.values()),[k for k,v in res.items() if not v]
dr={x['example_id']:{d['rubric_id']:d['reason'] for d in x['drop']} for v in res.values() for x in v['output']['examples']}
log=rd('validation_log.jsonl'); out=[]
for x in V:
    e=x['example_id']; keep=[]
    for q in ind[e]:
        if q['rubric_id'] in dr[e]: log.append(dict(example_id=e,rubric_id=q['source_rubric_id'],action='drop_consolidation',reason=dr[e][q['rubric_id']],original=q,replacements=[]))
        else: keep.append({k:v for k,v in q.items() if k!='rubric_id'})
    if x['task_type'] in('gap_fill','logical_completion'): keep+=[{**c,'origin':'common_fixed','source_rubric_id':None} for c in MCQ]
    out.append(dict(example_id=e,task_type=x['task_type'],rubrics=[dict(rubric_id=f'{e}_V{i:02d}',**q) for i,q in enumerate(keep,1)]))
w=lambda n,d:(R/'out'/n).write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in d))
w('rubrics_validated.jsonl',out); w('validation_log_full.jsonl',log)
d=defaultdict(list)
for x in out: d[x['task_type']].append(len(x['rubrics']))
for k,v in d.items(): print(k,min(v),max(v),round(sum(v)/len(v),1))
print('TOTAL',sum(map(sum,d.values())),Counter(q['origin'] for x in out for q in x['rubrics']))
