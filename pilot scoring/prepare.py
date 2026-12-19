import json,copy,hashlib
def save(f,x):
 with open(f+'.jsonl','w') as w:
  for row in x: print(json.dumps(row,ensure_ascii=False),file=w)
a,b=[json.load(open('input%d.json'%i)) for i in range(2)]
g=a['full_lesson_before_grammar_reference']['cases']['garden']['lesson']
s=b['finalize']['response']['lesson']
data=[];pairs=[]
def put(out,id,t,ctx,candidate,path):
 out.append(dict(example_id=id,component=t,context=ctx,candidate=candidate,path=path))
for n,l in enumerate([g,s],1):
 base='input0.full_lesson_before_grammar_reference.cases.garden.lesson' if n==1 else 'input1.finalize.response.lesson'
 c=dict(language=l['language'],level=l['level'],source=l['refined_text']['text'])
 x=copy.deepcopy(l)
 if n==2:
  x['grammar']=b['corrected-grammar']['result'];x['exercises']['gap_fill']=b['corrected-gap']['result']
 put(data,'L'+str(n),'Lesson Generation',dict(c,original=b['report_cases']['93_bus']['source'] if n==2 else None),x,base+(' + corrected-gap.result + corrected-grammar.result' if n==2 else ''))
 for j,m in enumerate(x['exercises']['matching']['items'],1):
  put(data,f'M{n}{j:02}','Matching Exercises',dict(c,target=m['phrase'],instruction=x['exercises']['matching']['instruction_ru']),m,base+f'.exercises.matching.items[{j-1}]')
 for ver,y in ([('After',x),('Before',l)] if n==2 else [('Main',x)]):
  for key,t,p in [('gap_fill','Gap-Fill Exercises','F'),('logical_completion','Logical Completion','C'),('grammar','Grammar Generation','G')]:
   if ver=='Before' and p=='C':continue
   z=y[key] if p=='G' else y['exercises'][key]
   path=('input1.corrected-'+('gap' if p=='F' else 'grammar')+'.result') if ver=='After' and p!='C' else base+('.grammar' if p=='G' else '.exercises.'+key)
   field='blocks' if p=='G' else 'questions'
   for j,q in enumerate(z[field],1):
    ctx=dict(c,topic=q['title_ru']) if p=='G' else dict(c,instruction=z['instruction_ru'],prompt=q['prompt'],choices=q['choices'])
    id=f'{p}{n}{j:02}'
    put(data if ver!='Before' else pairs,('B' if ver=='Before' else '')+id,t,ctx,q,path+f'.{field}[{j-1}]')
for i,r in enumerate(a['avatar_feedback']+[b['case_82'],dict(turns=[[u['role'],u['content']] for u in b['dialog-final']['turns']],feedback=b['feedback-final']['response']['feedback'])],1):
 put(data,'A'+str(i),'Avatar Feedback',dict(turns=r.get('turns',r.get('transcript')),goals=b['dialog-final']['phrases'] if i==5 else [],note=r.get('source_note')),r['feedback'],f'input0.avatar_feedback[{i-1}]' if i<=3 else ['input1.case_82','input1.feedback-final.response + dialog-final'][i-4])
assert len(data)==73 and len(pairs)==13
save('dataset',data);save('before',pairs)
save('generator_inputs',[{k:v for k,v in x.items() if k in ['example_id','component','context']} for x in data+pairs])
