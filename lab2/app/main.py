import asyncio
import json
import logging
import os
import time

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.trace import Status, StatusCode


class JsonFormatter(logging.Formatter):
    def format(self, record):
        ctx = trace.get_current_span().get_span_context()
        tid = format(ctx.trace_id, "032x") if ctx.is_valid else None
        return json.dumps(
            {
                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "level": record.levelname,
                "message": record.getMessage(),
                "trace_id": tid,
                "service": "demo-app",
            },
            ensure_ascii=False,
        )


# Настройка логирования
log = logging.getLogger("demo")
log.setLevel(logging.INFO)
handler = logging.StreamHandler()
handler.setFormatter(JsonFormatter())
log.addHandler(handler)

# Настройка OpenTelemetry
provider = TracerProvider(resource=Resource.create({"service.name": "demo-app"}))
provider.add_span_processor(
    BatchSpanProcessor(
        OTLPSpanExporter(
            endpoint=os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://jaeger:4317"),
            insecure=True,
        )
    )
)
trace.set_tracer_provider(provider)
tracer = trace.get_tracer("demo-app")

# Настройка метрик Prometheus
REQ = Counter("http_requests_total", "HTTP requests", ["method", "path", "status"])
ERR = Counter("http_errors_total", "HTTP 5xx responses", ["path"])
DUR = Histogram("http_request_duration_seconds", "HTTP duration", ["method", "path"])

# Инициализация приложения
app = FastAPI()


@app.middleware("http")
async def measure(request: Request, call_next):
    start, status = time.perf_counter(), 500
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        elapsed = time.perf_counter() - start
        path = request.url.path
        REQ.labels(request.method, path, str(status)).inc()
        DUR.labels(request.method, path).observe(elapsed)
        if status >= 500:
            ERR.labels(path).inc()


FastAPIInstrumentor.instrument_app(app)


@app.get("/", response_class=HTMLResponse)
async def home():
    return """
    <h1>Lab 2</h1>
    <button onclick="fetch('/error')">Cause an error</button>
    <button onclick="fetch('/delay')">Cause a delay</button>
    <button onclick="fetch('/load')">Load</button>
    """


@app.get("/work")
async def work():
    log.info("Work request processed")
    return {"result": "ok"}


@app.get("/error")
async def error():
    log.error("Demonstration error triggered")
    span = trace.get_current_span()
    span.set_status(Status(StatusCode.ERROR, "demo error"))
    return JSONResponse(status_code=500, content={"error": "demo error"})


@app.get("/delay")
async def delay():
    with tracer.start_as_current_span("slow-dependency") as span:
        await asyncio.sleep(2)
        span.set_attribute("demo.delay_seconds", 2)
        log.warning("Delayed request completed")
        return {"result": "delayed", "seconds": 2}


@app.get("/load")
async def load():
    async with httpx.AsyncClient(base_url="http://127.0.0.1:8000") as client:
        results = await asyncio.gather(
            *[client.get("/work") for _ in range(50)], return_exceptions=True
        )
        ok = sum(
            isinstance(x, httpx.Response) and x.status_code == 200 for x in results
        )
        log.info(f"Load generated: {ok}/50 successful")
        return {"generated": 50, "successful": ok}


@app.get("/metrics")
async def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/alertmanager/webhook")
async def alert_webhook(request: Request):
    payload = await request.json()
    log.warning(f"Alertmanager notification: {json.dumps(payload)}")
    return {"received": True}