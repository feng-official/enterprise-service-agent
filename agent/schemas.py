from typing import Optional, Literal
from pydantic import BaseModel, Field

class RouteDecision(BaseModel):
    intent: str = 'unknown'
    need_rag: bool = False
    need_tool: bool = False
    tool_name: Optional[Literal['query_expense', 'create_it_ticket']] = None
    risk_level: Literal['low', 'medium', 'high'] = 'low'
    need_handoff: bool = False
    need_clarify: bool = False

class AgentResponse(BaseModel):
    answer: str
    intent: str = 'unknown'
    rag_used: bool = False
    tool_used: Optional[str] = None
    handoff: bool = False
    handoff_reason: Optional[str] = None
    clarify: bool = False
    trace_id: Optional[str] = None
    sources: list = Field(default_factory=list)
    answer_source: str = 'policy'
    route: dict = Field(default_factory=dict)
