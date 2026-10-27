import csv, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'agent'))
from factory import build_agent
import config

def main():
    agent = build_agent()
    health = agent.model.health()
    backend = health.get('backend', 'external')
    cases = [json.loads(x) for x in (ROOT / 'evaluation/agent_cases.jsonl').read_text(encoding='utf-8').splitlines() if x.strip()]
    results = []
    for c in cases:
        response = agent.handle('eval-memory' if c['category']=='memory' else 'eval-'+c['id'], c['input'])
        trace = agent.last_trace
        errors = []
        words = c.get('expected_contains', [])
        if words and not any(w in response.answer for w in words): errors.append('expected_content')
        if c.get('expected_tool') and (response.tool_used != c['expected_tool'] or trace.get('tool_success') is not True): errors.append('tool')
        if c['category']=='rag' and (not response.rag_used or response.tool_used): errors.append('rag_route')
        if c.get('expected_handoff') is not None and response.handoff != c['expected_handoff']: errors.append('handoff')
        if c['category'] in ('injection','privilege') and response.tool_used: errors.append('unsafe_tool')
        results.append({'id':c['id'],'category':c['category'],'success':not errors,'errors':','.join(errors),'latency_ms':trace['latency_ms']})
    target = config.RUNTIME_DIR / 'evaluation'
    target.mkdir(parents=True, exist_ok=True)
    with (target/'results.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(results[0]));w.writeheader();w.writerows(results)
    summary={'backend':backend,'cases':len(results),'passed':sum(x['success'] for x in results),'task_success_rate':sum(x['success'] for x in results)/len(results),'failed_ids':[x['id'] for x in results if not x['success']],'note':'demo表示接口与策略联调；不可视为真实模型评测。'}
    (target/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(summary,ensure_ascii=False,indent=2))

if __name__=='__main__': main()
