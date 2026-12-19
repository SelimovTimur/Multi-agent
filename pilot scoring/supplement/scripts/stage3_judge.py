import json,sys
from pathlib import Path
from run_llm import run
from common_criteria import BA
R=Path(__file__).parent
rd=lambda n:[json.loads(l) for l in (R/'out'/n).read_text().splitlines()]
what,model,stage,workers=sys.argv[1],sys.argv[2],sys.argv[3],int(sys.argv[4])
K=('rubric_id','dimension','criterion','pass_condition','fail_condition')
def checker(eid,rubs):
    dim={q['rubric_id']:q['dimension'] for q in rubs}
    def ch(o):
        ev=o['evaluations']; assert sorted(x['rubric_id'] for x in ev)==sorted(dim),'each rubric_id must appear exactly once'
        for x in ev:
            s=x['score']; x['score']=int(s) if str(s) in('0','1') else str(s)
            assert x['score'] in(0,1,'NA','REVIEW'),f'bad score {s}'
            assert x['justification'].strip(),'empty justification'
            x['dimension']=dim[x['rubric_id']]
        o['example_id']=eid
    return ch
jobs=[]
if what=='main':
    rub={x['example_id']:x['rubrics'] for x in rd('rubrics_validated.jsonl')}
    for r in rd('dataset.jsonl'):
        e=r['example_id']; q=[{k:x[k] for k in K} for x in rub[e]]
        pl=dict(example_id=e,task_type=r['task_type'],task_requirements=r['task_requirements'],language=r['language'],cefr_level=r['cefr_level'],source_material=r['generator_input'],context=r['context'],candidate_output=r['candidate'],rubrics=q)
        jobs.append((e,pl,checker(e,q)))
else:
    req={r['task_type']:r['task_requirements'] for r in rd('dataset.jsonl')}
    for r in rd('before_after_dataset.jsonl'):
        e=r['blind_id']; q=[dict(rubric_id=f'{e}_{c}',**x) for c,x in BA[r['component']]]
        t='gap_fill' if r['component']=='gap_fill' else 'grammar_generation'
        jobs.append((e,dict(example_id=e,task_type=t,task_requirements=req[t],language='tatar',cefr_level=r['cefr_level'],source_material=dict(source_text=r['source_text']),candidate_output=r['candidate'],rubrics=q),checker(e,q)))
jobs.sort(key=lambda j:not j[0].startswith('LES'))
res=run(stage,jobs,'judge_system.txt',model,'high' if 'opus' in model else 'medium',workers=workers)
print('DONE',stage,'missing',[k for k,v in res.items() if not v],flush=True)
