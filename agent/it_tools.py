import json
import os
import random
from pathlib import Path
from threading import RLock
DATA_PATH = str(__import__('config').RUNTIME_DIR / 'it_tickets.json')
ISSUE_TYPES = {'vpn': 'VPN 连接问题', '邮箱': '邮箱登录问题', '网络': '网络故障', '电脑': '设备硬件故障', '软件': '软件安装需求', '权限': '系统权限申请'}
_WRITE_LOCK = RLock()

def _load():
    if not os.path.exists(DATA_PATH):
        return {}
    with open(DATA_PATH, encoding='utf-8') as f:
        return json.load(f)

def _save(data):
    path = Path(DATA_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_name(path.name + '.tmp')
    with temp_path.open('w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    try:
        os.replace(temp_path, path)
    except PermissionError:
        with path.open('w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        try:
            temp_path.unlink()
        except OSError:
            pass

def _guess_type(text):
    low = (text or '').lower()
    for key, name in ISSUE_TYPES.items():
        if key.lower() in low:
            return name
    return '其他 IT 问题'

def create_it_ticket(query, request_id=None):
    with _WRITE_LOCK:
        data = _load()
        if request_id:
            for item in data.values():
                if item.get('request_id') == request_id:
                    return {
                        'ticket_id': item['ticket_id'],
                        'issue': item['issue'],
                        'status': item['status'],
                        'message': '已找到相同请求创建的模拟工单。',
                    }
        tid = 'IT-%d' % (max([int(k.split('-')[1]) for k in data if k.startswith('IT-')] + [1028]) + 1)
        item = {'ticket_id': tid, 'issue': _guess_type(query or ''), 'status': '已创建', 'created_at': __import__('datetime').date.today().isoformat(), 'owner': 'IT 支持组', 'request_id': request_id}
        data[tid] = item
        _save(data)
        return {'ticket_id': tid, 'issue': item['issue'], 'status': '已创建', 'message': '模拟工单已创建；尚未对接真实IT服务系统。'}
if __name__ == '__main__':
    print(create_it_ticket('我的 VPN 无法连接，请帮我提交工单'))
