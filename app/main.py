"""Web server for the screening tool. Uploads are read, screened and forgotten: nothing is stored or logged."""
import json
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from screening.pipeline import Screener
from screening.schema import FileProblem

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
MAX_BYTES = 4_000_000  # Vercel accepts request bodies up to 4.5 MB
SCREENER = Screener()
EVIDENCE = {"evaluation": json.loads((ROOT / "results" / "product_evaluation.json").read_text(encoding="utf-8")),
            "assumptions": json.loads((ROOT / "product" / "assumptions.json").read_text(encoding="utf-8")),
            "version": SCREENER.meta["version"], "alert_limit": SCREENER.meta["alert_limit"]}
HEADERS = {
    "Content-Security-Policy": "default-src 'self'; img-src 'self' data:; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "Permissions-Policy": "camera=(), microphone=(), geolocation=()"}

app = FastAPI(title="VeriBean", docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(GZipMiddleware, minimum_size=1000)


@app.middleware("http")
async def headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.update(HEADERS)
    path = request.url.path
    response.headers["Cache-Control"] = "no-store" if path == "/api/check" else "public, max-age=604800" if path.startswith("/static/fonts/") else "public, max-age=0, must-revalidate"
    return response


def problem(message, status=422):
    return JSONResponse({"problem": message}, status)


def decode(body):
    if body[:2] == b"PK" or body[:4] == b"\xd0\xcf\x11\xe0":
        raise FileProblem("This is an Excel workbook. Open it, choose Save As, pick CSV, and upload that file.")
    if body[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return body.decode("utf-16", "replace")
    try:
        text = body.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = body.decode("cp1252", "replace")
    if "\x00" in text:
        raise FileProblem("This is not a text file. Export the measurements as CSV and try again.")
    return text


@app.post("/api/check")
async def check(request: Request, variety: str = "", target: str = "95"):
    body = bytearray()
    async for chunk in request.stream():
        body += chunk
        if len(body) > MAX_BYTES:
            return problem("The file is larger than 4 MB. Upload one sample at a time.", 413)
    try:
        try:
            goal = float(target) / 100
        except ValueError:
            raise FileProblem("The purity target must be a number, such as 95.") from None
        return JSONResponse(await run_in_threadpool(lambda: SCREENER.screen(decode(bytes(body)), variety, goal)))
    except FileProblem as e:
        return problem(str(e))


@app.get("/api/evidence")
def evidence():
    return EVIDENCE


@app.get("/api/health")
def health():
    return {"ok": True, "version": SCREENER.meta["version"]}


def page(name):
    return lambda: FileResponse(HERE / "pages" / f"{name}.html")


for route, name in (("/", "home"), ("/check", "check"), ("/evidence", "evidence"), ("/business", "business")):
    app.add_api_route(route, page(name), methods=["GET", "HEAD"])
app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
app.mount("/samples", StaticFiles(directory=HERE / "samples"), name="samples")


@app.exception_handler(404)
async def missing(request: Request, _):
    if request.url.path.startswith("/api/"):
        return problem("There is nothing at this address.", 404)
    return FileResponse(HERE / "pages" / "missing.html", 404)
