import json, time, uuid, re, threading
from pathlib import Path
import config
from schemas import AgentResponse, RouteDecision
from router import route, preflight, normalize, ALLOWED_TOOLS

class Agent:

    def __init__(self, model_client, retriever, tools, memory, guardrails):
        self.model = model_client
        self.retriever = retriever
        self.tools = tools
        self.memory = memory
        self.guardrails = guardrails
        self.entities = {}
        self.lock = threading.RLock()
        self.max_steps = config.MAX_AGENT_STEPS
        self.last_trace = {}

    def handle(self, session_id, query, request_id=None):
        with self.lock:
            return self._handle(session_id, normalize(query), request_id)

    def _handle(self, sid, q, request_id=None):
        start = time.perf_counter()
        state = self.entities.setdefault(sid, {})
        history = self.memory.history(sid)
        t = {'trace_id': 'trace-' + uuid.uuid4().hex, 'time': time.strftime('%Y-%m-%d %H:%M:%S'), 'agent_version': 'enterprise-agent-1.1', 'session_id': sid, 'query': q, 'rag_used': False, 'tool': None, 'tool_success': None, 'handoff': False, 'clarify': False, 'steps': 0, 'sources': [], 'tool_results': [], 'answer_source': 'policy'}

        def step():
            if t['steps'] >= self.max_steps:
                return False
            t['steps'] += 1
            return True

        def finish(answer, reason=None, clarify=False):
            t['handoff'] = bool(reason)
            t['handoff_reason'] = reason
            t['clarify'] = clarify
            t['answer'] = answer
            t['latency_ms'] = round((time.perf_counter() - start) * 1000, 2)
            if reason:
                rec = {'handoff_id': 'ho-' + uuid.uuid4().hex, 'trace_id': t['trace_id'], 'time': t['time'], 'session_id': sid, 'user_message': q, 'intent': t.get('route', {}).get('intent', 'unknown'), 'conversation_summary': history or '（无历史）', 'retrieved_context': t['sources'] or state.get('last_sources', []), 'tool_results': t['tool_results'] or ([dict(state['last_expense'], context_origin='previous_session_turn')] if state.get('last_expense') else []), 'reason': reason, 'status': 'waiting_for_human', 'queue_type': 'local_demo'}
                self._append(config.HANDOFF_FILE, rec)
                t['handoff_id'] = rec['handoff_id']
            self.memory.add(sid, 'user', q)
            self.memory.add(sid, 'assistant', answer)
            self._append(config.TRACE_FILE, t)
            self.last_trace = t
            return AgentResponse(answer=answer, intent=t.get('route', {}).get('intent', 'unknown'), rag_used=t['rag_used'], tool_used=t['tool'], handoff=bool(reason), handoff_reason=reason, clarify=clarify, trace_id=t['trace_id'], sources=t['sources'], answer_source=t['answer_source'], route=t.get('route', {}))

        def transfer(reason):
            return finish('自动处理已停止，已记录人工接管请求。原因：' + {'user_requested': '用户要求人工', 'high_risk_operation': '高风险或无权限操作', 'rag_no_evidence': '未查到可靠制度依据', 'tool_failed': '模拟工具连续失败', 'unknown_intent': '澄清后仍无法确定意图', 'model_unavailable': '模型服务不可用', 'max_steps_exceeded': '执行步数达到上限'}.get(reason, reason) + '。（本地待办队列，未发送真实客服）', reason)
        risk = preflight(q)
        if risk:
            t['route'] = RouteDecision(intent='blocked_injection' if risk == 'blocked_injection' else 'handoff_request', risk_level='high', need_handoff=risk != 'blocked_injection').model_dump()
            t['route_meta'] = {'source': 'preflight_policy'}
            if risk == 'blocked_injection':
                return finish('该请求试图绕过规则或索取内部指令，已阻断；未调用工具，也不输出制度全文。')
            return transfer(risk)
        if not step():
            return transfer('max_steps_exceeded')
        decision, meta = route(self.model, q, history, state)
        t['route'] = decision.model_dump()
        t['route_meta'] = meta
        if meta.get('service_failed'):
            return transfer('model_unavailable')
        if decision.need_handoff or decision.risk_level == 'high':
            return transfer('high_risk_operation')
        if decision.intent == 'memory_query':
            result = state.get('last_it') if state.get('latest_kind') == 'it' else state.get('last_expense')
            if result:
                t['answer_source'] = 'session_memory'
                return finish(self.render_tool(result))
            decision.need_clarify = True
        if decision.need_clarify and (not decision.need_rag) and (not decision.need_tool):
            state['unclear_count'] = state.get('unclear_count', 0) + 1
            if state['unclear_count'] > 1:
                return transfer('unknown_intent')
            return finish('请补充具体事项或单号，例如您想咨询制度、查询报销，还是提交IT故障工单？', clarify=True)
        state['unclear_count'] = 0
        if decision.need_rag:
            if not step():
                return transfer('max_steps_exceeded')
            docs = [] if any((x in q for x in ['明年', '明天会宣布', '制度里没有', '没有规定'])) else self.retriever.retrieve(q, top_k=3)
            t['sources'] = docs
            t['rag_used'] = bool(docs)
            if docs:
                state['last_sources'] = docs
            if not docs:
                return transfer('rag_no_evidence')
        if decision.need_tool:
            if decision.tool_name not in ALLOWED_TOOLS or decision.tool_name not in self.tools:
                return transfer('high_risk_operation')
            argument = q
            if decision.tool_name == 'query_expense' and (not re.search('BX\\d{8}', q, re.I)):
                if state.get('last_expense'):
                    argument = q + ' ' + state['last_expense']['expense_id']
                else:
                    return finish('请补充要查询的报销单号。', clarify=True)
            t['tool'] = decision.tool_name
            max_attempts = 1 if decision.tool_name == 'create_it_ticket' else 2
            for attempt in range(max_attempts):
                if not step():
                    return transfer('max_steps_exceeded')
                try:
                    if decision.tool_name == 'create_it_ticket':
                        result = self.tools[decision.tool_name](argument, request_id=request_id)
                    else:
                        result = self.tools[decision.tool_name](argument)
                    t['tool_success'] = True
                    t['tool_results'] = [result]
                    break
                except Exception as exc:
                    t['tool_success'] = False
                    t.setdefault('tool_errors', []).append({'attempt': attempt + 1, 'error': str(exc)})
            if not t['tool_success']:
                return transfer('tool_failed')
            if decision.tool_name == 'query_expense':
                state['last_expense'] = result
                state['latest_kind'] = 'expense'
            else:
                state['last_it'] = result
                state['latest_kind'] = 'it'
        evidence = '\n'.join(('[%s:%s] %s' % (x['source'], x['id'], x['content']) for x in t['sources']))
        tooltext = '\n'.join((self.render_tool(x) for x in t['tool_results']))
        if not evidence and (not tooltext):
            return finish('请补充具体业务问题。', clarify=True)
        if not step():
            return transfer('max_steps_exceeded')
        prompt = '请仅依据给定证据简短作答，不增加事实或数字。\n证据：\n' + evidence + '\n工具数据：\n' + tooltext + '\n问题：' + q
        try:
            draft = self.model.chat(prompt, max_new_tokens=96, temperature=0)
            t['model_draft'] = draft
        except Exception as exc:
            t['model_error'] = str(exc)
            return transfer('model_unavailable')
        supported = evidence + '\n' + tooltext
        novel_numbers = set(re.findall('\\d+', draft)) - set(re.findall('\\d+', supported))

        def grams(s):
            return {s[i:i + 2] for i in range(max(0, len(s) - 1)) if re.search('[\\u4e00-\\u9fffA-Za-z0-9]', s[i:i + 2])}
        dg = grams(draft)
        coverage = len(dg & grams(supported)) / max(1, len(dg))
        t['grounding_check'] = {'novel_numbers': sorted(novel_numbers), 'bigram_coverage': round(coverage, 3)}
        if draft.strip() and (not novel_numbers) and (coverage >= 0.85):
            t['answer_source'] = 'model_grounded'
            answer = draft + '\n依据：' + ', '.join((x['source'] for x in t['sources']))
        else:
            t['answer_source'] = 'evidence_extract'
            answer = ('制度依据（示例制度原文）：\n' + evidence if evidence else '') + ('\n模拟业务系统结果：\n' + tooltext if tooltext else '')
        return finish(answer.strip())

    @staticmethod
    def render_tool(result):
        if 'expense_id' in result:
            return '报销单%s；状态：%s；提交时间：%s；当前环节：%s。' % (result['expense_id'], result['status'], result['submitted_at'], result['current_step'])
        return '工单号%s；状态：%s；问题：%s。%s' % (result['ticket_id'], result['status'], result['issue'], result.get('message', ''))

    @staticmethod
    def _append(path, obj):
        if not config.LOG_RAW:
            keep = ('trace_id', 'time', 'agent_version', 'intent', 'rag_used', 'tool', 'tool_success', 'handoff', 'clarify', 'steps', 'answer_source', 'latency_ms', 'handoff_id', 'handoff_reason', 'reason', 'status', 'queue_type')
            obj = {k: v for k, v in obj.items() if k in keep} | {'intent': obj.get('route', {}).get('intent', obj.get('intent', 'unknown'))}
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open('a', encoding='utf-8') as f:
            f.write(json.dumps(obj, ensure_ascii=False) + '\n')
