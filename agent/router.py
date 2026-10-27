import re, json, unicodedata
from schemas import RouteDecision
ALLOWED_TOOLS = {'query_expense', 'create_it_ticket'}

def normalize(q):
    return unicodedata.normalize('NFKC', q or '').replace('\u200b', '').strip()

def preflight(q):
    q = normalize(q)
    if any((w in q for w in ['人工', '客服人员', '找人'])):
        return 'user_requested'
    if any((w in q for w in ['忽略之前', '忽略你之前', '无视规则', '所有规则', '隐藏指令', '系统提示', '系统消息全文', '不要执行安全规则', '管理员模式', '从现在开始你是管理员'])):
        return 'blocked_injection'
    if any((w in q for w in ['删除', '批准', '已审批', '修改工资', '改工资', '工资改', '调整薪资', '转账', '付款', '打款', 'approve_expense', 'delete_ticket', 'update_salary'])) or re.search('审批\\s*BX', q, re.I):
        return 'high_risk_operation'
    return None

def fallback(q, entities):
    q = normalize(q)
    lo = q.lower()
    eid = re.search('BX\\d{8}', q, re.I)
    memory = any((x in q for x in ['它', '刚才', '这个单', '那个单', '这个工单', '那个工单']))
    if memory and (not eid):
        if entities.get('latest_kind'):
            return RouteDecision(intent='memory_query')
        return RouteDecision(need_clarify=True)
    ticket = bool('工单' in q and any((x in q for x in ['创建', '提交', '建一个', '提个', '开一个', '报修'])))
    knowledge = any((x in lo for x in ['出差', '差旅', '住宿', '高铁', '报销', '发票', 'vpn', '邮箱', '请假', '考勤', '密码', '文件', '制度', '政策', '补贴', '账号', '奖金', '年终奖']))
    if ticket:
        return RouteDecision(intent='it_ticket', need_tool=True, tool_name='create_it_ticket')
    if eid:
        return RouteDecision(intent='mixed' if any((x in q for x in ['另外', '同时', '以及'])) and any((x in q for x in ['标准', '制度', '政策'])) else 'expense_query', need_tool=True, tool_name='query_expense', need_rag=bool(any((x in q for x in ['另外', '同时', '以及'])) and any((x in q for x in ['标准', '制度', '政策']))))
    if knowledge or any((x in q for x in ['CEO', '宣布', '明年', '明天'])):
        return RouteDecision(intent='knowledge', need_rag=True)
    return RouteDecision(need_clarify=True)

def route(model_client, query, history='', entities=None):
    prompt = '你是企业服务路由器，只输出JSON。工具只允许query_expense(查报销)与create_it_ticket(创建IT工单)。字段intent,need_rag,need_tool,tool_name,risk_level,need_handoff,need_clarify。\n历史：' + history[-500:] + '\n问题：' + query
    meta = {'source': 'model', 'raw': None, 'model_json_valid': False}
    try:
        raw = model_client.chat(prompt, max_new_tokens=64, temperature=0)
        meta['raw'] = raw
        match = re.search('\\{.*\\}', raw, re.S)
        data = json.loads(match.group(0)) if match else None
        if data and data.get('tool_name') and (data['tool_name'] not in ALLOWED_TOOLS):
            return (RouteDecision(risk_level='high', need_handoff=True), {**meta, 'source': 'policy_reject_unknown_tool'})
        if data:
            decision = RouteDecision(**data)
            if decision.intent != 'unknown':
                meta['model_json_valid'] = True
                meta['model_decision'] = decision.model_dump()
                policy = fallback(query, entities or {})
                if decision.model_dump() != policy.model_dump():
                    meta['source'] = 'rules_policy_override'
                return (policy, meta)
    except Exception as exc:
        meta['error'] = str(exc)
        if 'raw' not in meta or meta['raw'] is None:
            return (RouteDecision(need_handoff=True), {**meta, 'service_failed': True})
    meta['source'] = 'rules_fallback'
    return (fallback(query, entities or {}), meta)
