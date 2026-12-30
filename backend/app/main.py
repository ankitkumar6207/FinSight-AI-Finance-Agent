from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth.router import router as auth_router
from app.dashboard.router import router as dashboard_router
from app.db.session import get_db
from app.gmail.router import router as gmail_router
from app.insights.router import router as insights_router
from app.transactions.router import router as transactions_router

app = FastAPI(title="FinSight API")

app.include_router(auth_router)
app.include_router(transactions_router)
app.include_router(gmail_router)
app.include_router(dashboard_router)
app.include_router(insights_router)


@app.get("/health")
def health(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        raise HTTPException(status_code=503, detail="Database is not reachable")

    return {"api": "ok", "database": "ok"}