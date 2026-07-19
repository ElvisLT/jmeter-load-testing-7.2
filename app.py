import time
from fastapi import FastAPI, HTTPException, Header
import jwt
from datetime import datetime, timedelta, timezone
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from fastapi.responses import Response

app = FastAPI()

# База данных в памяти
users = {}
tokens = {}
SECRET_KEY = "super_secret"

# Метрики Prometheus
REQUEST_COUNT = Counter(
    "api_requests_total", "Количество API запросов", ["endpoint", "method", "status"]
)
RESPONSE_TIME = Histogram("api_response_time_seconds", "Время ответа API", ["endpoint"])


def generate_token(username):
    payload = {"sub": username, "exp": datetime.now(timezone.utc) + timedelta(hours=1)}
    return jwt.encode(payload, SECRET_KEY, algorithm="HS256")


# Эндпоинт, откуда Prometheus будет забирать метрики
@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/register")
def register(username: str, password: str):
    start_time = time.time()
    try:
        users[username] = password
        REQUEST_COUNT.labels(endpoint="register", method="POST", status="200").inc()
        return {"message": "User registered successfully"}
    except Exception:
        REQUEST_COUNT.labels(endpoint="register", method="POST", status="500").inc()
        raise
    finally:
        RESPONSE_TIME.labels(endpoint="register").observe(time.time() - start_time)


@app.post("/login")
def login(username: str, password: str):
    start_time = time.time()
    if username in users and users[username] == password:
        token = generate_token(username)
        tokens[token] = username
        REQUEST_COUNT.labels(endpoint="login", method="POST", status="200").inc()
        RESPONSE_TIME.labels(endpoint="login").observe(time.time() - start_time)
        return {"token": token}

    REQUEST_COUNT.labels(endpoint="login", method="POST", status="401").inc()
    RESPONSE_TIME.labels(endpoint="login").observe(time.time() - start_time)
    raise HTTPException(status_code=401, detail="Invalid credentials")


@app.get("/user")
def get_user(authorization: str = Header(None)):
    start_time = time.time()
    if authorization and authorization in tokens:
        REQUEST_COUNT.labels(endpoint="user", method="GET", status="200").inc()
        RESPONSE_TIME.labels(endpoint="user").observe(time.time() - start_time)
        return {"username": tokens[authorization], "full_name": "John Doe"}

    REQUEST_COUNT.labels(endpoint="user", method="GET", status="401").inc()
    RESPONSE_TIME.labels(endpoint="user").observe(time.time() - start_time)
    raise HTTPException(status_code=401, detail="Invalid token")
