from fastapi import FastAPI
from database import get_db
from routers.report_router import router as report_router
from routers.donate_router import router as donate_router
app = FastAPI(title="Blacklist & Donate API")

@app.on_event("startup")
async def on_startup():
    db = next(get_db())

app.include_router(report_router)
app.include_router(donate_router)
