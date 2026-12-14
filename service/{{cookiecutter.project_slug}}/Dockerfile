# syntax=docker/dockerfile:1.7
FROM ghcr.io/astral-sh/uv:0.5.11-python{{ cookiecutter.python_version }}-bookworm-slim AS builder
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PROJECT_ENVIRONMENT=/opt/venv
WORKDIR /build
COPY pyproject.toml README.md uv.lock* ./
RUN --mount=type=cache,target=/root/.cache/uv uv sync --no-dev --no-install-project --frozen || uv sync --no-dev --no-install-project
COPY src ./src
RUN --mount=type=cache,target=/root/.cache/uv uv sync --no-dev --no-editable --frozen || uv sync --no-dev --no-editable

FROM python:{{ cookiecutter.python_version }}-slim-bookworm AS runtime
LABEL org.opencontainers.image.title="{{ cookiecutter.project_slug }}" org.opencontainers.image.description="{{ cookiecutter.description|replace('\\', '/')|replace('"', "'") }}"
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PATH="/opt/venv/bin:$PATH"
RUN groupadd -g 10001 app && useradd -u 10001 -g app -M -s /usr/sbin/nologin app
COPY --from=builder --chown=app:app /opt/venv /opt/venv
USER 10001
WORKDIR /app
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s --retries=3 CMD ["python", "-c", "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8080/healthz', timeout=2).status == 200 else 1)"]
CMD ["uvicorn", "{{ cookiecutter.package_name }}.main:app", "--host", "0.0.0.0", "--port", "8080"]
