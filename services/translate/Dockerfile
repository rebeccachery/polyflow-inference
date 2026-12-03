# Build from repo root:  docker build -f services/translate/Dockerfile --build-arg WITH_MODEL=true .
FROM python:3.12-slim

ARG WITH_MODEL=false
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HF_HOME=/tmp/hf \
    PIP_NO_CACHE_DIR=1

WORKDIR /app
COPY libs/pfcommon /tmp/pfcommon
COPY services/translate/requirements*.txt ./
RUN pip install /tmp/pfcommon -r requirements.txt \
 && if [ "$WITH_MODEL" = "true" ]; then pip install -r requirements-model.txt; fi \
 && rm -rf /tmp/pfcommon

COPY services/translate/app ./app

RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin app
USER 10001
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1", "--no-access-log"]
