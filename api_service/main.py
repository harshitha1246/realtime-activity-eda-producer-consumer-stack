import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

logging.basicConfig(
    level=logging.INFO,
    format='{"ts":"%(asctime)s","level":"%(levelname)s","service":"api_service","logger":"%(name)s","msg":"%(message)s"}',
)

from api_service.routes import router

app = FastAPI(
    title="Real-Time Activity Tracker API",
    version="1.0.0",
    description="Event-driven user activity tracker with RabbitMQ, MySQL, and Redis",
)
app.include_router(router)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=400,
        content={
            "status": "error",
            "message": "Invalid request payload",
            "details": exc.errors(),
        },
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
