from automatic import write
import json,csv,hashlib
from statistics import mean
from collections import Counter
def read(n):
 rows=list(map(json.loads,open(n+'.jsonl')))
 d={v['example_id']:v for v in rows};assert len(d)==len(rows)
 return d
for line in open('freeze.sha256'):
 h,n=line.split();assert hashlib.sha256(open(n,'rb').read()).hexdigest()==h
def load(a,b,c):
 d,r,s=map(read,[a,b,c]);assert d.keys()==r.keys()==s.keys()
 for i,v in d.items():
  rr=r[i]['rubrics'];e=s[i]['evaluations']
  assert len(rr)==len(e)
  for t,u in zip(rr,e):
   assert all(t[k]==u[k] for k in ('rubric_id','dimension')) and u['score'] in (1,0,'REVIEW','NA') and u['justification'].strip() and u['evidence'].strip(),i
   u['criterion']=t['criterion']
  v['e']=e
 return d
main=load('dataset','rubrics_validated','scored_rubrics')
before=load('before','before_rubrics','before_scored')
after={i:main[i] for i in main if i.startswith(('G2','F2'))}
assert len(before)==len(after)==13 and len(main)==73
for i in after:assert [x['criterion'] for x in after[i]['e']]==[x['criterion'] for x in before['B'+i]['e']]
def sel(d,p):return {i:v for i,v in d.items() if i.startswith(p)}
def stats(d,dim=None):
 scores=[];c=Counter()
 for v in d.values():
  a=[u['score'] for u in v['e'] if dim==None or dim==u['dimension']]
  c.update(a);a=[x for x in a if type(x)==int]
  if a:scores.append(100*mean(a))
 n=sum(c.values())
 return [len(scores),n,c[1]+c[0],c[1],c[0],c['NA'],c['REVIEW'],round(100*c['NA']/n,4),round(100*c['REVIEW']/n,4),mean(scores) if scores else None]
head=['scored_examples','rubrics','valid','passed','failed','NA','REVIEW','NA_pct','REVIEW_pct','score_pct']
write('example_scores',[['example_id','component']+head]+[[i,v['component']]+stats({i:v}) for i,v in main.items()])
cats=[[next(iter(sel(main,p).values()))['component']]+stats(sel(main,p)) for p in 'LGMFCA']
overall=['Overall']+stats(main);overall[-1]=mean(x[-1] for x in cats)
dims=sorted({u['dimension'] for v in main.values() for u in v['e']})
write('summary_metrics',[['scope','name']+head]+[['component']+x for x in cats+[overall]]+[['dimension',k]+stats(main,k) for k in dims])
compare=[]
for p,label in [('','Combined'),('F','Gap-Fill'),('G','Grammar')]:
 for m in ['Answer Correctness','Source Fidelity','Linguistic Accuracy','Explanation Consistency','Exercise Quality']:
  a,b=stats(sel(before,'B'+p),m),stats(sel(after,p),m)
  compare.append([label,m,a[0],b[0],a[2],b[2],a[-1],b[-1],b[-1]-a[-1]])
write('before_after',[['scope','dimension','before_n','after_n','before_valid','after_valid','before_pct','after_pct','delta_pp']]+compare)
auto=list(csv.DictReader(open('automated_metrics.csv',encoding='utf-8-sig')))
def table(title,heads,rows):
 return '## '+title+'\n\n| '+' | '.join(heads)+' |\n|---|'+'---:|'*(len(heads)-1)+'\n'+''.join('| '+' | '.join(map(str,x))+' |\n' for x in rows)+'\n'
s=table('Table 1. Rubric-Based Evaluation',['Component','Samples','Rubrics','Score'],[[x[0],x[1],x[2],f'{x[-1]:.2f}%'] for x in cats+[overall]])
s+=f'Equal-weight mean of six components. Two lessons contribute to multiple categories. {overall[4]} passed, {overall[5]} failed, {overall[6]} NA and {overall[7]} REVIEW. Only binary decisions count toward scores.\n\n'
s+=table('Table 2. Automated Evaluation',['Metric','Result'],[[name,'%.2f%% (%s/%s)'%(float(auto[j]['percent']),auto[j]['numerator'],auto[j]['denominator'])] for j,name in [(0,'Vocabulary Grounding'),(14,'Structural Correctness'),(4,'Exact Sentence Reconstruction · Gap-Fill'),(5,'Exact Sentence Reconstruction · Logical'),(6,'Source Fidelity · Grammar Examples'),(9,'Feedback Grounding'),(10,'Student Response Coverage'),(15,'WER · words'),(16,'CER · characters')]])
s+='Exact matches measure wording. Valid paraphrases can differ. ASR results cover one controlled recording.\n\n'
s+=table('Table 3. Impact of Rule-Based Validation',['Metric','Before','After','Difference'],[[x[1],f'{x[-3]:.2f}%',f'{x[-2]:.2f}%',f'{x[-1]:+.2f} pp'] for x in compare[:5]])
s+='LLM judge, lesson 2 only. Each version contains 10 gap-fill questions and 3 grammar blocks. Prompts and one grammar topic changed. This is a descriptive comparison. Separately, exact gap-fill reconstruction rose from 6/10 to 10/10.\n'
open('tables.md','w').write(s)
for i,v in (main|before).items():
 for u in v['e']:
  if u['score']==0:print(u['rubric_id'],u['justification'][:130])
from html import escape as h
def item(rid,src,ans):
 i=rid.split('.')[0];v=(main|before)[i];u=next(t for t in v['e'] if t['rubric_id']==rid)
 assert u['score']==0
 return f"## {rid} · {u['dimension']} · 0\n\nИсходный текст — {src}\n\nОтвет модели — {ans}\n\nКритерий — {u['criterion']}\n\nОбоснование — {u['justification']}\n\n"
errors=item('L1.R03','Киләсе язда без тагын яңа орлыклар чәчәргә телибез.',main['L1']['candidate']['frank_text']['segments'][-1]['translation_ru'])
errors+=item('F105.R04','Яңгыр яуган көннәрдә су сибәргә кирәк түгел.','C · су сибәргә кирәк түгел. '+main['F105']['candidate']['explanation_ru'])
errors+=item('C210.R02','Мин шәһәрдә яшим. Минем мәктәбем өйдән ерак.',main['C210']['candidate']['prompt'])
errors+=item('A5.R06',main['A5']['context']['turns'][-2][1],main['A5']['candidate'].split('Стоит поправить: ')[1].split('\n')[0])
errors+=item('BF201.R03','Мин шәһәрдә яшим.','Before · Мин шәһәр___ яшим. Ключ «-да».')
open('errors.md','w').write(errors)
html="""<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>На родном · Pilot evaluation</title><style>body{font:16px/1.5 system-ui;color:#173047;max-width:880px;margin:auto;padding:4vw}h1{font-size:38px;letter-spacing:-1px}h2{font-size:22px;margin-top:2em}table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}td,th{text-align:right;padding:8px;border-bottom:1px solid #dfe7ed}td:first-child,th:first-child{text-align:left}th,summary{background:#e8f4f3;color:#075b56}summary{cursor:pointer;padding:9px;margin:5px 0}p{color:#405568}details p{padding:10px;border-left:3px solid #44998c}small{color:#12645b;letter-spacing:1px}@media print{table,h2{break-inside:avoid}h2{break-after:avoid}details{display:none}}</style><small>НА РОДНОМ &nbsp; / &nbsp; TATAR A1–A2 &nbsp; / &nbsp; 19 DEC 2026</small><h1>Pilot evaluation</h1><p>Saved Qwen 3.7 Plus outputs · GPT-6 (Codex) judge · No independent linguistic review</p>"""
for part in (s+'\n# Примеры ошибок\n\n'+errors).strip().split('\n\n'):
 part=part.strip()
 if part.startswith('|'):
  html+='<table>'
  for j,line in enumerate(part.splitlines()):
   if j==1:continue
   tag='td' if j else 'th'
   html+='<tr>'+''.join(f'<{tag}>{h(y.strip())}</{tag}>' for y in line.strip('|').split('|'))+'</tr>'
  html+='</table>'
 else:
  tag='h2' if part.startswith('#') else 'p';html+=f'<{tag}>'+h(part.lstrip('# '))+f'</{tag}>'
html+='<h2>Все решения судьи</h2>'
for i,v in (main|before).items():
 html+=f"<details><summary>{i} · {v['component']} · {stats({i:v})[-1]:.2f}%</summary>"
 for u in v['e']:html+='<p><b>'+h(str(u['score'])+' · '+u['rubric_id']+' · '+u['criterion'])+'</b><br>'+h(u['justification'])+'<br><i>'+h(u['evidence'])+'</i></p>'
 html+='</details>'
open('report.html','w').write(html+'</html>')
