import json
from pathlib import Path
from run_llm import run
R=Path(__file__).parent
DIM={"Answer Correctness","Source Fidelity","Linguistic Accuracy","Translation Accuracy","Explanation Quality","Exercise Quality","Completeness","Pedagogical Value","Evidence Grounding"}
rows=[json.loads(l) for l in (R/'out/dataset.jsonl').read_text().splitlines()]
def mk(r):
    pl=dict(example_id=r['example_id'],task_type=r['task_type'],language=r['language'],cefr_level=r['cefr_level'],task_requirements=r['task_requirements'],**r['generator_input'],context=r['context'])
    assert 'candidate' not in pl
    def ch(o):
        assert o['example_id']==r['example_id'],'wrong example_id'
        assert 2<=len(o['rubrics'])<=12,'wrong number of rubrics'
        for i,x in enumerate(o['rubrics'],1):
            assert x['dimension'] in DIM,f"unknown dimension {x['dimension']}"
            assert all(x[k].strip() for k in('criterion','pass_condition','fail_condition'))
            x['rubric_id']=f"{r['example_id']}_R{i:02d}"
    return r['example_id'],pl,ch
res=run('rubrics',[mk(r) for r in rows],'rubric_generator_system.txt','claude-sonnet-5-5','medium')
if all(res.values()):
    (R/'out/rubrics.jsonl').write_text(''.join(json.dumps({'example_id':r['example_id'],'task_type':r['task_type'],'rubrics':res[r['example_id']]['output']['rubrics']},ensure_ascii=False)+'\n' for r in rows))
    print('total rubrics',sum(len(v['output']['rubrics']) for v in res.values()))
else: print('MISSING',[k for k,v in res.items() if not v])
