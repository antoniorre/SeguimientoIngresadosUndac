FROM node:24-bookworm-slim AS node
FROM python:3.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 MPLCONFIGDIR=/tmp/matplotlib
WORKDIR /app
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --uid 10001 --create-home web
COPY --chown=web:web app app
COPY --chown=web:web node/server.mjs node/server.mjs
COPY --chown=web:web config.py run.py ./
COPY --chown=web:web docker/render/start.py ./start_render.py
RUN mkdir -p app/static/uploads && chown -R web:web app/static/uploads
USER web
EXPOSE 10000
CMD ["python", "start_render.py"]
