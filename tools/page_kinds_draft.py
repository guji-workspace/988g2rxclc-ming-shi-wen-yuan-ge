import json, sys, os, shutil
T='/home/user/ai-team/全书整理/二十四史/文渊阁元数据/data'
S='/tmp/claude-0/src'
books={'song':('988g0y29zh',3,[1,3,62,100]),'liao':('988g08gtg1',2,[1,2,10,12]),'jin':('988g847j7k',2,[1,3,14,22]),'yuan':('988g0zxp8q',2,[1,3,30,40]),'ming':('988g2rxclc',2,[1,3,26,60])}
def rng(ps):
    ps=sorted(ps);out=[];s=p=None
    for x in ps:
        if s is None:s=p=x
        elif x==p+1:p=x
        else:out.append((s,p));s=p=x
    if s is not None:out.append((s,p))
    return [f"{a}-{b}" if a!=b else str(a) for a,b in out]
for key,(bid,w,pil) in books.items():
    plan=json.load(open(f'{T}/vols_plan_draft_{key}.json')); prof=json.load(open(f'{T}/pageprofile_{key}.json'))
    data=f'/root/.guji-data/main/{bid}'
    os.makedirs(f'{data}/corpus',exist_ok=True)
    shutil.copy(f'/tmp/claude-0/wit/{key}_wyg_daizhige.txt',f'{data}/corpus/{key}_wyg_daizhige.txt')
    shutil.copy(f'{S}/pins/{key}.jsonl',f'{data}/corpus/page_pins.jsonl')
    for n in pil:
        p=plan[n-1]; v=f'{n:0{w}d}'; x=prof['vols'][p['vol']]
        def leaves(runs): return {d for s,e in runs for d in range(s,e+1)}
        emp=leaves(x['empty_runs']); muluset=leaves(x['mulu_runs']); cov=leaves(x['cover_runs'])
        rows=[r for r in json.load(open(f"{S}/splits_{p['vol']}.json")) if p['start']<=r['ia_leaf']<=p['end']]
        table=[];roster=[];cover=[]
        for k,r in enumerate(rows,1):
            L=r['ia_leaf']
            if L in emp: table.append(k)
            elif L in muluset: roster.append(k)
        # 册首书衣：leaf==start 且 cover
        kinds={}
        if table: kinds['table']=rng(table)
        if roster: kinds['roster']=rng(roster)
        y=f'{data}/books/{v}.yaml'
        s=open(y,encoding='utf-8').read().split('\npage_kinds:')[0].rstrip('\n')
        s+=f'\nreferences:\n  - {{file: {key}_wyg_daizhige.txt, quality: best, line_is_column: true}}\nparams:\n  align_ref:\n    page_pins: page_pins.jsonl\n'
        if kinds:
            s+='page_kinds:\n'+''.join(f'  {k}: {json.dumps(v2)}\n' for k,v2 in kinds.items())
        open(y,'w',encoding='utf-8').write(s)
        print(key,v,{k:len(v2) for k,v2 in kinds.items()}, {k:v2[:4] for k,v2 in kinds.items()})
