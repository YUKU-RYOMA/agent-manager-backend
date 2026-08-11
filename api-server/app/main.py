from fastapi import FastAPI
from .api import register_routers

app = FastAPI(title='AI Agent Kanban API', version='1.0.0')
register_routers(app)
