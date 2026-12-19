"""Resumable parallel runner. Each request = fresh isolated context, no tools, no project settings."""
import json, os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
BIN=os.environ['CLAUDE_CODE_EXECPATH']; ROOT=Path(__file__).parent; ISO=ROOT.parent/'iso'
def parse(t):
    t=t.strip(); m=re.search(r'\{.*\}',t,re.S)
    return json.loads(m.group(0))
def one(stage,key,system,payload,model,effort,check):
    p=ROOT/'raw'/stage/f'{key}.json'
    if p.exists(): return key,json.loads(p.read_text()),True
    p.parent.mkdir(parents=True,exist_ok=True); err=''
    for attempt in range(1,4):
        msg=json.dumps(payload,ensure_ascii=False,indent=1)+(f'\n\nYour previous reply was rejected: {err}. Return only valid JSON.' if err else '')
        try:
            r=subprocess.run([BIN,'-p','--model',model,'--effort',effort,'--system-prompt-file',str(ROOT/'prompts'/system),'--tools','','--setting-sources','',
              '--strict-mcp-config','--disable-slash-commands','--no-session-persistence','--output-format','json'],input=msg,capture_output=True,text=True,timeout=420,cwd=ISO)
            d=json.loads(r.stdout)
        except Exception as ex:
            err=''; print(key,'transport',type(ex).__name__,flush=True); time.sleep(5); continue
        if d.get('is_error'):
            print(key,'API',str(d.get('result'))[:200],flush=True)
            if re.search(r'limit',str(d.get('result')),re.I): return key,None,False
            time.sleep(8); continue
        try:
            out=parse(d['result']); check(out)
        except Exception as ex:
            err=f'{type(ex).__name__}: {ex}'; print(key,'rejected',err[:200],flush=True); continue
        rec=dict(model=[m for m in d['modelUsage'] if 'haiku' not in m] or list(d['modelUsage']),attempt=attempt,cost=d.get('total_cost_usd'),ms=d.get('duration_ms'),output=out)
        p.write_text(json.dumps(rec,ensure_ascii=False)); return key,rec,False
    return key,None,False
def run(stage,jobs,system,model,effort,workers=6):
    t=time.time(); res={}; cost=0
    with ThreadPoolExecutor(workers) as ex:
        fs=[ex.submit(one,stage,k,system,pl,model,effort,ch) for k,pl,ch in jobs]
        for i,f in enumerate(as_completed(fs),1):
            k,rec,cached=f.result(); res[k]=rec
            if rec: cost+=rec['cost'] or 0
            if i%10==0 or i==len(fs): print(f'{stage} {i}/{len(fs)} ok={sum(v is not None for v in res.values())} {time.time()-t:.0f}s list-price-eq=${cost:.2f}',flush=True)
    return res
