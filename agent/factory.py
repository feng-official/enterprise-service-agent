from engine import Agent
from model_client import ModelClient
from retriever import Retriever
from session_memory import SessionMemory
from expense_tools import query_expense
from it_tools import create_it_ticket

def build_agent():
    return Agent(ModelClient(), Retriever(), {'query_expense': query_expense, 'create_it_ticket': create_it_ticket}, SessionMemory(), None)
