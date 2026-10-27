import os, json, time
from fastapi import FastAPI
from schemas import ChatRequest, ChatResponse
from service_config import MODEL_VERSION

BACKEND = os.getenv('MODEL_BACKEND', 'demo')
if BACKEND not in ('demo', 'transformers'):
    raise ValueError('MODEL_BACKEND must be demo or transformers')
app = FastAPI(title='Enterprise Model Service', version='1.1.0')
if BACKEND == 'transformers':
    from model_loader import load_model
    from inference import generate_answer
    tokenizer, model = load_model()

@app.get('/health')
def health():
    return {'status': 'ok', 'backend': BACKEND, 'model_version': MODEL_VERSION}

@app.post('/chat', response_model=ChatResponse)
def chat(req: ChatRequest):
    start = time.perf_counter()
    if BACKEND == 'demo':
        if req.message.startswith('你是企业服务路由器'):
            answer = json.dumps({'intent': 'unknown', 'need_clarify': True})
        else:
            answer = '[DEMO] 请以检索证据或模拟工具结果为准。'
    else:
        answer = generate_answer(tokenizer, model, req.message, req.max_new_tokens, req.temperature)
    return ChatResponse(answer=answer, model_version=('demo' if BACKEND == 'demo' else MODEL_VERSION), latency_ms=round((time.perf_counter()-start)*1000, 2))
