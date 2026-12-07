FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 MPLCONFIGDIR=/tmp/matplotlib
WORKDIR /app
COPY requirements.txt .
RUN python -m pip install --no-cache-dir --index-url https://pypi.org/simple --timeout 120 --retries 10 "pip==26.2.1"
RUN python -m pip install --no-cache-dir --index-url https://pypi.org/simple --timeout 120 --retries 10 --resume-retries 10 --progress-bar off -r requirements.txt
RUN useradd --uid 10001 --create-home web
COPY --chown=web:web app app
COPY --chown=web:web config.py run.py bootstrap_admin.py ./
RUN mkdir -p app/static/uploads && chown -R web:web app/static/uploads
USER web
EXPOSE 5000
CMD ["sh", "-c", "flask --app run upgrade-accounts && flask --app run upgrade-school && exec gunicorn --bind 0.0.0.0:5000 --workers 2 --timeout 60 run:app"]
