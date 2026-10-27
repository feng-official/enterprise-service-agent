from pydantic import BaseModel, Field

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, description='用户问题')
    max_new_tokens: int = Field(default=128, ge=1, le=1024)
    temperature: float = Field(default=0.0, ge=0.0, le=2.0)

class ChatResponse(BaseModel):
    answer: str
    model_version: str
    latency_ms: float
