import json, html, statistics, sys
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'agent'))
import config
trace=Path(config.TRACE_FILE)
rows=[json.loads(x) for x in trace.read_text(encoding='utf-8').splitlines() if x.strip()] if trace.exists() else []
lat=sorted(float(x['latency_ms']) for x in rows if 'latency_ms' in x)
def quantile(values):
    i=(len(values)-1)*.95;lo=int(i)
    return values[lo]+(values[min(lo+1,len(values)-1)]-values[lo])*(i-lo)
count=Counter(x.get('intent','unknown') for x in rows)
tools=[x for x in rows if x.get('tool')]
metrics={'requests':len(rows),'avg_ms':round(statistics.mean(lat),2) if lat else None,'p95_ms':round(quantile(lat),2) if lat else None,'handoff_rate':sum(bool(x.get('handoff')) for x in rows)/len(rows) if rows else None,'tool_error_rate':sum(x.get('tool_success') is False for x in tools)/len(tools) if tools else None}
scope='demo / 外部模型混合风险：日志未带后端标识；评估时请使用独立RUNTIME_DIR区分后端。'
head=''.join('<tr><td>'+html.escape(k)+'</td><td>'+str(v if v is not None else '未采集')+'</td></tr>' for k,v in metrics.items())
intent=''.join('<tr><td>'+html.escape(k)+'</td><td>'+str(v)+'</td></tr>' for k,v in sorted(count.items()))
out=ROOT/'docs/dashboard.html'
page='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Agent运行监控</title><style>body{font:16px/1.7 sans-serif;max-width:900px;margin:35px auto;padding:0 20px;color:#203047}table{border-collapse:collapse;width:100%;margin:20px 0}td,th{border-bottom:1px solid #ddd;padding:10px;text-align:left}h1{color:#163b66}small{color:#64748b}</style><h1>Agent 运行监控</h1><p>本地日志聚合快照。未采集项保持空缺，无实时刷新或长期漂移结论。</p><h2>性能与流程</h2><table><tr><th>指标</th><th>结果</th></tr>'''+head+'''</table><h2>意图分布</h2><table><tr><th>意图</th><th>数量</th></tr>'''+intent+'</table><small>'+scope+'</small></html>'
out.write_text(page,encoding='utf-8');print('Dashboard:',out)
