from fastapi import FastAPI

from src.routers import private, public

app = FastAPI()

app.include_router(public.router)
app.include_router(private.router)
