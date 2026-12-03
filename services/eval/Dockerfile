# Build from repo root:  docker build -f services/eval/Dockerfile .
FROM python:3.12-slim
ARG WITH_MODEL=false
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
COPY services/eval/requirements.txt ./
RUN pip install -r requirements.txt
COPY services/eval/evaluator ./evaluator
COPY services/eval/data ./data
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin app
USER 10001
ENTRYPOINT ["python", "-m", "evaluator.run"]
