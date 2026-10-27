import os
from pathlib import Path
from dotenv import load_dotenv
ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / '.env')
MODEL_API = os.getenv('MODEL_API', 'http://127.0.0.1:18000')
MODEL_TIMEOUT = int(os.getenv('MODEL_TIMEOUT', '120'))
MAX_NEW_TOKENS = int(os.getenv('MAX_NEW_TOKENS', '96'))
TEMPERATURE = float(os.getenv('TEMPERATURE', '0'))
RAG_TOP_K = int(os.getenv('RAG_TOP_K', '3'))
MAX_AGENT_STEPS = int(os.getenv('MAX_AGENT_STEPS', '4'))
RUNTIME_DIR = Path(os.getenv('RUNTIME_DIR', str(ROOT / 'runtime'))).resolve()
LOG_DIR = str(RUNTIME_DIR / 'logs')
TRACE_FILE = str(Path(LOG_DIR) / 'agent_trace.jsonl')
HANDOFF_FILE = str(Path(LOG_DIR) / 'handoff.jsonl')
KNOWLEDGE_DIR = str(ROOT / 'data/knowledge')
INDEX_DIR = str(ROOT / 'data/index')
LOG_RAW = os.getenv('LOG_RAW', 'false').lower() == 'true'
