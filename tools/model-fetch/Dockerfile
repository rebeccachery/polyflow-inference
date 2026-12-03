# Heavy image (torch) used only by the one-shot model-fetch Job, never by serving pods.
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 HF_HOME=/tmp/hf
RUN pip install torch --index-url https://download.pytorch.org/whl/cpu \
 && pip install "ctranslate2>=4.0" "transformers>=4.40" sentencepiece "huggingface_hub>=0.23"
COPY tools/model-fetch/fetch.py /app/fetch.py
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin app
USER 10001
ENTRYPOINT ["python", "/app/fetch.py"]
