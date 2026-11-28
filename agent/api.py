from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from factory import build_agent

app = FastAPI(title='Enterprise Service Agent', version='1.1.0')
agent = build_agent()

class AskRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=100)
    message: str = Field(min_length=1, max_length=3000)
    request_id: str | None = Field(default=None, min_length=1, max_length=100)

@app.get('/health')
def health():
    return {'status': 'ok', 'service': 'enterprise-agent', 'business_backend': 'local_demo'}

@app.get('/', response_class=HTMLResponse)
def home():
    return (Path(__file__).parent / 'static/index.html').read_text(encoding='utf-8')

@app.post('/ask')
def ask(req: AskRequest):
    return agent.handle(req.session_id, req.message, req.request_id).model_dump()
