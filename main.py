from fastapi import FastAPI

from src.routers import private, public

app = FastAPI()

@app.get("/")
def root():
    return {"message": "API is running"}
    
app.include_router(public.router)
app.include_router(private.router)
