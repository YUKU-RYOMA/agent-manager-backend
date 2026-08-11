from .tasks import router as tasks_router
from .agents import router as agents_router
from .executions import router as executions_router
from .activities import router as activities_router
from .events import router as events_router

def register_routers(app):
    for router in (tasks_router, agents_router, executions_router, activities_router, events_router):
        app.include_router(router)
