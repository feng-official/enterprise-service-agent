import json
import os
import re
DATA_PATH = str(__import__('pathlib').Path(__file__).resolve().parents[1] / 'data/fixtures/expenses.json')
ID_PATTERN = re.compile('BX\\d{8}')

def _load():
    with open(DATA_PATH, encoding='utf-8') as f:
        return json.load(f)

def extract_expense_id(text):
    m = ID_PATTERN.search(text or '')
    return m.group(0) if m else None

def query_expense(query):
    expense_id = extract_expense_id(query)
    if not expense_id:
        raise KeyError('未能从请求中识别报销单号：%s' % query)
    data = _load()
    if expense_id not in data:
        raise KeyError('报销单不存在：%s' % expense_id)
    item = data[expense_id]
    return {'expense_id': item['expense_id'], 'employee': item['employee'], 'amount': item['amount'], 'status': item['status'], 'submitted_at': item['submitted_at'], 'current_step': next((s['name'] for s in item['steps'] if not s['done']), '已完成')}
if __name__ == '__main__':
    print(query_expense('查一下 BX20261003'))
