import json, os, re, sys, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), '02_agent'))
from config import INDEX_DIR, RAG_TOP_K
STOP = {'公司', '制度', '规定', '员工', '什么', '多少', '需要', '哪些', '怎么', '如何', '一下', '请问', '可以'}

def words(s):
    s = s.lower()
    runs = re.findall('[a-z0-9]+|[\\u4e00-\\u9fff]+', s)
    out = set()
    for x in runs:
        if x.isascii():
            out.add(x)
        else:
            out.update((x[i:i + 2] for i in range(len(x) - 1)))
    return out - STOP

class Retriever:

    def __init__(self, index_path=None):
        self.index_path = index_path or os.path.join(INDEX_DIR, 'keyword_index.json')
        with open(self.index_path, encoding='utf-8') as f:
            self.docs = json.load(f)['docs']

    def retrieve(self, query, top_k=None):
        tokens = words(query)
        rows = []
        if not tokens:
            return []
        for d in self.docs:
            overlap = tokens & words(d['content'])
            score = len(overlap) / len(tokens)
            if score >= 0.15:
                rows.append({'id': d['id'], 'source': d['source'], 'content': d['content'], 'score': round(score, 4)})
        rows.sort(key=lambda x: x['score'], reverse=True)
        return rows[:top_k or RAG_TOP_K]
