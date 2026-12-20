FROM python:3.12-slim AS build
WORKDIR /build
COPY requirements.lock pyproject.toml ./
COPY src/wkg/ ./src/wkg/
COPY third_party/ ./third_party/
RUN python -m venv /opt/venv && /opt/venv/bin/pip install --no-cache-dir -r requirements.lock && /opt/venv/bin/pip install --no-cache-dir --no-deps --no-build-isolation . && /opt/venv/bin/pip check

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PATH="/opt/venv/bin:$PATH"
COPY --from=build /opt/venv /opt/venv
COPY third_party/ /licenses/
COPY scripts/smoke.py /app/smoke.py
WORKDIR /app
USER 10001:10001
CMD ["uvicorn","wkg.server:app","--host","0.0.0.0","--port","8080","--no-access-log","--no-proxy-headers","--workers","1"]
