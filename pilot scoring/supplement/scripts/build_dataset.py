"""Extract the 73-example dataset + the Before/After set from the pinned repository files."""
import json, re, sys
from pathlib import Path
DATA, REPO, OUT = map(Path, sys.argv[1:4])
E = json.loads((DATA/'ml-evaluation-samples.json').read_text())
A = json.loads((DATA/'ml-acceptance-samples.json').read_text())
garden_src = re.search(r"GARDEN = '''(.*?)'''", (REPO/'llm_service/evals/run_quality.py').read_text(), re.S).group(1)
L1 = E['full_lesson_before_grammar_reference']['cases']['garden']['lesson']
L2 = A['finalize']['response']['lesson']
P1 = 'ml-evaluation-samples.json#/full_lesson_before_grammar_reference/cases/garden/lesson'
P2 = 'ml-acceptance-samples.json#/finalize/response/lesson'
LESSONS = [
 dict(id='L1_garden', L=L1, path=P1, level='A2', source=garden_src,
      source_note='Original input text: constant GARDEN in llm_service/evals/run_quality.py at the pinned commit.'),
 dict(id='L2_routine', L=L2, path=P2, level='A1', source=A['controlled-asr']['text'],
      source_note='Original input text: ASR transcript (ml-acceptance-samples.json#/controlled-asr/text) that was fed to the pipeline.'),
]
REQ = {
 'lesson_generation': ('Build a complete lesson for Russian-speaking learners of Tatar from the original source text. Required parts: '
   'refined_text (light editing only: typos, punctuation, unambiguous recognition errors; all ideas, facts and their order preserved, nothing added or rewritten); '
   'frank_text (the whole text split into segments with Russian translation and short word notes); topic title, summary and 2-3 learning objectives in Russian; '
   '10 key expressions quoted from the text with Russian translation and a usage example; three exercises of 10 items each '
   '(matching, gap_fill, logical_completion; multiple-choice questions have 3 options and one correct answer); 3 grammar blocks based on constructions in the text.'),
 'grammar_generation': ('Produce one grammar block on the given topic for Russian-speaking learners: title, explanation in Russian, examples in Tatar with Russian translation, '
   'and one practice task with an expected answer. The construction must occur in the source text and examples should use material from the source text.'),
 'matching': ('Provide the Russian translation for the target Tatar expression taken from the source text. The learner will match Tatar expressions with their Russian translations.'),
 'gap_fill': ('Multiple-choice question with one gap and three options. Provide the key (correct option) and a short explanation in Russian of why it is correct.'),
 'logical_completion': ('Multiple-choice question: choose the continuation of the sentence that agrees with the source text. Three options. Provide the key and a short explanation in Russian of why it is correct.'),
 'avatar_feedback': ('After a Tatar conversation between a student and an AI avatar, write feedback in Russian on the student\'s speech. Expected content: observations about successes and, '
   'if there are any, errors, each quoting the student\'s own words and explaining them; and one concrete next step. If there is little student speech, few observations are acceptable. '
   'Avatar words must not be attributed to the student, and not using a target expression is not an error if the student was not asked for it.'),
}
rows = []
def add(eid, ttype, lesson, path, ginput, cand, **ctx):
    rows.append(dict(example_id=eid, task_type=ttype, lesson_id=lesson['id'] if lesson else None,
        language='tatar', cefr_level=lesson['level'] if lesson else ctx.pop('level', None), provenance=path,
        task_requirements=REQ[ttype], generator_input=ginput, context=ctx, candidate=cand))
n = dict(LES=0, GRM=0, MAT=0, GAP=0, LOG=0, AVT=0)
def nid(k): n[k]+=1; return f'{k}_{n[k]:03d}'
for S in LESSONS:
    L, ref = S['L'], S['L']['refined_text']['text']
    add(nid('LES'), 'lesson_generation', S, S['path'], dict(original_source_text=S['source']), L, source_note=S['source_note'])
for S in LESSONS:
    L, ref = S['L'], S['L']['refined_text']['text']
    note = 'source_text is the refined lesson text: exercises and grammar were generated from it.'
    for i,b in enumerate(L['grammar']['blocks']):
        add(nid('GRM'),'grammar_generation',S,f"{S['path']}/grammar/blocks/{i}",dict(source_text=ref,grammar_topic=b['title_ru']),b,source_note=note)
for S in LESSONS:
    L, ref = S['L'], S['L']['refined_text']['text']
    for i,m in enumerate(L['exercises']['matching']['items']):
        add(nid('MAT'),'matching',S,f"{S['path']}/exercises/matching/items/{i}",dict(source_text=ref,target_expression=m['phrase']),dict(phrase=m['phrase'],translation_ru=m['translation_ru']),source_note=note)
for key,pre in (('gap_fill','GAP'),('logical_completion','LOG')):
    for S in LESSONS:
        L, ref = S['L'], S['L']['refined_text']['text']
        for i,q in enumerate(L['exercises'][key]['questions']):
            add(nid(pre),key,S,f"{S['path']}/exercises/{key}/questions/{i}",
                dict(source_text=ref,question=q['prompt'],options=q['choices']),
                dict(question=q['prompt'],options=q['choices'],correct_choice_id=q['correct_choice_id'],explanation_ru=q['explanation_ru']),source_note=note)
def tr(t): return [dict(turn=i+1,role=r,content=c) for i,(r,c) in enumerate(t)]
dlg = [(t['role'],t['content']) for t in A['dialog-final']['turns']]
goals = [o['text'] for o in A['saved_student_content']['objectives']]
phr = A['dialog-final']['phrases']
AV = [
 ('ml-evaluation-samples.json#/avatar_feedback/0', E['avatar_feedback'][0]['transcript'], E['avatar_feedback'][0]['feedback'], None, 'Text dialogue.'),
 ('ml-evaluation-samples.json#/avatar_feedback/1', E['avatar_feedback'][1]['transcript'], E['avatar_feedback'][1]['feedback'], None, 'Text dialogue.'),
 ('ml-acceptance-samples.json#/case_82', A['case_82']['turns'], A['case_82']['feedback'], None, 'Text dialogue. '+A['case_82']['source_note']),
 ('ml-acceptance-samples.json#/corrected-feedback', dlg[:6], A['corrected-feedback']['result'], (goals,phr),
   'Student turns come from speech recognition and may contain recognition errors.'),
 ('ml-acceptance-samples.json#/feedback-final', dlg, A['feedback-final']['response']['feedback'], (goals,phr),
   'Student turns come from speech recognition and may contain recognition errors.'),
]
for path,t,fb,g,note in AV:
    gi = dict(transcript=tr(t), roles=dict(avatar='AI conversation partner', student='learner'))
    gi['learning_objectives'] = g[0] if g else 'not recorded'
    gi['target_phrases'] = g[1] if g else 'not recorded'
    add(nid('AVT'),'avatar_feedback',None,path,gi,dict(feedback_ru=fb),source_note=note,level='A1' if g else None)
(OUT/'dataset.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows))
# Before/After set (lesson 2): blinded ids, the judge never sees the version
import random
ba=[]
ref=L2['refined_text']['text']
for ver,g,gr,pg,pr in (('before',L2['exercises']['gap_fill'],L2['grammar'],P2+'/exercises/gap_fill',P2+'/grammar'),
                 ('after',A['corrected-gap']['result'],A['corrected-grammar']['result'],'ml-acceptance-samples.json#/corrected-gap/result','ml-acceptance-samples.json#/corrected-grammar/result')):
    for i,q in enumerate(g['questions']):
        ba.append(dict(component='gap_fill',version=ver,index=i+1,provenance=f'{pg}/questions/{i}',source_text=ref,cefr_level='A1',
             candidate=dict(question=q['prompt'],options=q['choices'],correct_choice_id=q['correct_choice_id'],explanation_ru=q['explanation_ru'])))
    for i,b in enumerate(gr['blocks']):
        ba.append(dict(component='grammar',version=ver,index=i+1,provenance=f'{pr}/blocks/{i}',source_text=ref,cefr_level='A1',candidate=b))
random.Random(20261219).shuffle(ba)
for i,r in enumerate(ba): r['blind_id']=f'BA_{i+1:03d}'
(OUT/'before_after_dataset.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in ba))
from collections import Counter
print(Counter(r['task_type'] for r in rows), len(rows), Counter((r['component'],r['version']) for r in ba))
print('garden source == refined:', garden_src==L1['refined_text']['text'])
import difflib
a,b=A['controlled-asr']['text'].split(),L2['refined_text']['text'].split()
print('L2 source vs refined:',[ (a[i1:i2],b[j1:j2]) for t,i1,i2,j1,j2 in difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes() if t!='equal'])
