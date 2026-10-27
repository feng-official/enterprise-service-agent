import json, re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

def build():
    docs = []
    for path in sorted((ROOT / 'data/knowledge').glob('*.txt')):
        title = ''
        chunks = []
        for line in path.read_text(encoding='utf-8').splitlines():
            line = line.strip()
            if not line:
                continue
            if re.match(r'^[一二三四五六七八九十]+、', line):
                title = line
            elif re.match(r'^\d+[.．]', line):
                chunks.append(title + '。' + line)
            elif chunks:
                chunks[-1] += ' ' + line
        for i, content in enumerate(chunks):
            docs.append({'id': f'{path.stem}-{i:03d}', 'source': path.stem, 'content': content})
    output = ROOT / 'data/index/keyword_index.json'
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps({'version': 'keyword-1.1', 'docs': docs}, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'Indexed {len(docs)} policy clauses')

if __name__ == '__main__':
    build()
