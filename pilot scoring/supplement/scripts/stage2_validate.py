import json
from pathlib import Path
from run_llm import run
from common_criteria import MCQ
R=Path(__file__).parent
DIM={"Answer Correctness","Source Fidelity","Linguistic Accuracy","Translation Accuracy","Explanation Quality","Exercise Quality","Completeness","Pedagogical Value","Evidence Grounding"}
rows={r['example_id']:r for r in map(json.loads,(R/'out/dataset.jsonl').read_text().splitlines())}
rub={r['example_id']:r for r in map(json.loads,(R/'out/rubrics.jsonl').read_text().splitlines())}
def batches():
    size=dict(lesson_generation=1,grammar_generation=2,avatar_feedback=2,matching=4,gap_fill=3,logical_completion=3)
    g={}
    for e,r in rows.items(): g.setdefault((r['task_type'],r['lesson_id']),[]).append(e)
    for (t,l),es in g.items():
        for i in range(0,len(es),size[t]): yield t,es[i:i+size[t]]
jobs=[]
for t,es in batches():
    pl=dict(task_type=t,task_requirements=rows[es[0]]['task_requirements'])
    if t in('gap_fill','logical_completion'): pl['fixed_common_criteria_added_to_every_item']=[c['criterion'] for c in MCQ]
    pl['examples']=[dict(example_id=e,cefr_level=rows[e]['cefr_level'],**rows[e]['generator_input'],context=rows[e]['context'],draft_rubrics=rub[e]['rubrics']) for e in es]
    def ch(o,es=es):
        got={x['example_id']:x for x in o['examples']}; assert set(got)==set(es),'examples mismatch'
        for e in es:
            ids=[d['rubric_id'] for d in got[e]['decisions']]; want=[x['rubric_id'] for x in rub[e]['rubrics']]
            assert sorted(ids)==sorted(want),f'{e}: every rubric must appear exactly once'
            for d in got[e]['decisions']:
                n=len(d['replacements']); a=d['action']
                assert (a in('keep','drop') and n==0) or (a=='rewrite' and n==1) or (a=='split' and n>=2),f"{d['rubric_id']}: bad replacements for {a}"
                assert all(x['dimension'] in DIM for x in d['replacements']),'unknown dimension'
    jobs.append((es[0]+'_'+es[-1],pl,ch))
res=run('validate',jobs,'rubric_validator_system.txt','claude-opus-5-5','medium',workers=10)
assert all(res.values()),[k for k,v in res.items() if not v]
log=[]; out=[]; from collections import Counter; C=Counter()
dec={x['example_id']:{d['rubric_id']:d for d in x['decisions']} for v in res.values() for x in v['output']['examples']}
for e in rows:
    new=[]
    for x in rub[e]['rubrics']:
        d=dec[e][x['rubric_id']]; C[d['action']]+=1
        if d['action']=='keep': new.append({**{k:x[k] for k in('dimension','criterion','pass_condition','fail_condition')},'origin':'generated','source_rubric_id':x['rubric_id']})
        else:
            log.append(dict(example_id=e,rubric_id=x['rubric_id'],action=d['action'],reason=d['reason'],original=x,replacements=d['replacements']))
            new+=[{**{k:y[k] for k in('dimension','criterion','pass_condition','fail_condition')},'origin':'generated_'+d['action'],'source_rubric_id':x['rubric_id']} for y in d['replacements']]
    if rows[e]['task_type'] in('gap_fill','logical_completion'): new+=[{**c,'origin':'common_fixed','source_rubric_id':None} for c in MCQ]
    out.append(dict(example_id=e,task_type=rows[e]['task_type'],rubrics=[dict(rubric_id=f'{e}_V{i:02d}',**x) for i,x in enumerate(new,1)]))
(R/'out/rubrics_validated_draft.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in out))
(R/'out/validation_log.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in log))
print(C,'validated total',sum(len(x['rubrics']) for x in out))
