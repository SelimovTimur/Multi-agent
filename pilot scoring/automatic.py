import re,json,csv,unicodedata
from collections import defaultdict
def norm(s):return ' '.join(re.findall(r'[^\W_]+',unicodedata.normalize('NFC',s).casefold()))
def found(s,t):return ' '+norm(s)+' ' in ' '+norm(t)+' '
def edits(x,y):
 prev=[(j,0,0,j) for j in range(len(y)+1)]
 def add(r,k):return tuple(n+int(i in (0,k)) for i,n in enumerate(r))
 for i,a in enumerate(x,1):
  cur=[(i,0,i,0)]
  for j,b in enumerate(y,1):
   cur.append(prev[j-1] if a==b else min(add(prev[j-1],1),add(prev[j],2),add(cur[-1],3)))
  prev=cur
 return prev[-1]
def write(name,rows):
 with open(name+'.csv','w',newline='',encoding='utf-8-sig') as f:csv.writer(f).writerows(rows)
audit=[];agg=defaultdict(list)
def log(m,r,detail):
 audit.append([i,m,int(r),detail]);agg[m].append(int(r))
for file in ['dataset','before']:
 for row in map(json.loads,open(file+'.jsonl')):
  i=row['example_id'];q=row['candidate'];c=row['context'];s=c.get('source','');p=i.lstrip('B')[0]
  prefix='Before ' if i.startswith('B') else ''
  if p=='L':
   for w in q['keywords']['items']:log('Vocabulary Grounding',found(w['phrase'],s),w['phrase'])
   lex={(z['phrase'],z['translation_ru']) for z in q['keywords']['items']}
   ids=set()
  if p=='M':
   log('Matching Structure',bool(q['id'] and q['id'] not in ids and q['phrase'] and q['translation_ru']),q['phrase']);ids.add(q['id'])
   log('Dictionary Agreement',(q['phrase'],q['translation_ru']) in lex,q['phrase'])
  if p in 'CF':
   ch=q['choices'];k=[z['text'] for z in ch if z['id']==q['correct_choice_id']]
   log(prefix+'MCQ Structure',len(k)==1 and len(ch)==len(set(z['id'] for z in ch))==len(set(norm(z['text']) for z in ch))==3 and all(norm(z['text']) for z in ch) and bool(q['prompt'] and q['explanation_ru']),q['prompt'])
   v=k[0]
   if p=='F':t=re.sub('_+',v[1:] if v.startswith('-') else ' '+v,q['prompt'])
   else:t=re.sub(r'\.{3}|…',' ',q['prompt'])+v
   ok=norm(t) in [norm(z) for z in re.split('[.!?]',s)]
   log(prefix+('Gap-Fill' if p=='F' else 'Logical')+' Exact Reconstruction',ok,t)
   if i.startswith('F2'):log('After Gap-Fill Exact Reconstruction',ok,t)
  if p=='G':
   for z in q['examples']:
    t=z['target_text'];log(prefix+'Grammar Example Source Fidelity',found(t,s),t)
    if i.startswith('G2'):log('After Grammar Example Source Fidelity',found(t,s),t)
  if p=='A':
   turns=[t for role,t in c['turns'] if role=='student']
   quotes=re.findall(r'(?:Получилось|Стоит поправить):\s*«([^»]+)»',q)
   for t in quotes:log('Feedback Quotation Grounding',any(found(t,u) for u in turns),t)
   for u in turns:log('Student Response Coverage',any(found(t,u) for t in quotes),u)
agg['Structural Correctness']=agg['Matching Structure']+agg['MCQ Structure']
rows=[['metric','numerator','denominator','percent','S','D','I']]+[[k,sum(v),len(v),round(100*sum(v)/len(v),4)] + ['']*3 for k,v in agg.items()]
b=json.load(open('input1.json'))
for m in ['WER','CER']:
 x,y=map(norm,[b['controlled_audio_source'],b['controlled-asr']['text']])
 if m=='WER':x,y=x.split(),y.split()
 e,*ops=edits(x,y);rows.append([m,e,len(x),100*e/len(x),*ops])
write('automated_metrics',rows);write('automatic_trace',[['id','metric','pass','evidence']]+audit)
