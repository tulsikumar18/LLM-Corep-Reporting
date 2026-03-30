from fastapi import FastAPI
from app.api.report_router import router as report_router

app = FastAPI(title="PRISM Regulatory Engine")

app.include_router(report_router, prefix="/api", tags=["reports"])

@app.get("/")
def root():
    return {"message": "PRISM Engine Running"}