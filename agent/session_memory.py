from collections import OrderedDict

class SessionMemory:

    def __init__(self, max_turns=6):
        self.sessions = OrderedDict()
        self.max_turns = max_turns

    def add(self, session_id, role, content):
        if session_id not in self.sessions:
            self.sessions[session_id] = []
        self.sessions[session_id].append({'role': role, 'content': content})
        if len(self.sessions[session_id]) > self.max_turns * 2:
            self.sessions[session_id] = self.sessions[session_id][-(self.max_turns * 2):]

    def history(self, session_id, limit=None):
        items = self.sessions.get(session_id, [])
        if limit:
            items = items[-limit:]
        lines = []
        for m in items:
            prefix = '用户' if m['role'] == 'user' else '助手'
            lines.append('%s：%s' % (prefix, m['content']))
        return '\n'.join(lines)

    def raw(self, session_id):
        return list(self.sessions.get(session_id, []))

    def clear(self, session_id):
        self.sessions.pop(session_id, None)

    def summary(self, session_id):
        items = self.sessions.get(session_id, [])
        if not items:
            return '（无历史）'
        return self.history(session_id, limit=4)
if __name__ == '__main__':
    m = SessionMemory()
    m.add('s001', 'user', '查一下 BX20261003')
    m.add('s001', 'assistant', '目前财务审核中。')
    m.add('s001', 'user', '它是什么时候提交的？')
    print(m.history('s001'))
