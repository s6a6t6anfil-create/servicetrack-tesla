FROM python:3.12-slim-bookworm

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    DJANGO_SETTINGS_MODULE=config.container_settings

WORKDIR /app
COPY requirements.txt requirements-container.txt ./
RUN pip install --no-cache-dir -r requirements-container.txt \
    && addgroup --system servicetrack \
    && adduser --system --ingroup servicetrack --no-create-home servicetrack \
    && install -d -o servicetrack -g servicetrack /app/staticfiles

COPY manage.py ./
COPY config ./config
COPY workshop ./workshop
COPY static ./static
COPY templates ./templates
COPY --chmod=755 deploy/start.sh ./deploy/start.sh

USER servicetrack
EXPOSE 8000
CMD ["./deploy/start.sh"]
