# syntax=docker/dockerfile:1

# ---------------------------------------------------------------------------
# builder: install the locked dependencies and the package into /app/.venv
# ---------------------------------------------------------------------------
FROM python:3.12-slim-bookworm AS builder

COPY --from=ghcr.io/astral-sh/uv:0.13.6 /uv /usr/local/bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /app

# Dependencies first, so this layer is reused when only the source changes
COPY pyproject.toml uv.lock README.md ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-install-project

COPY src ./src
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-editable


# ---------------------------------------------------------------------------
# test: run the test suite inside the image
#   docker build --target test .
# ---------------------------------------------------------------------------
FROM builder AS test

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-editable
COPY tests ./tests
COPY db ./db
COPY compose.yaml .env.example ./
RUN uv run --no-sync pytest -q


# ---------------------------------------------------------------------------
# runtime: the image that runs the bot (default target)
# ---------------------------------------------------------------------------
FROM python:3.12-slim-bookworm AS runtime

# Tesseract with exactly the languages the bot uses; tzdata for the TZ setting
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        tesseract-ocr \
        tesseract-ocr-eng tesseract-ocr-ell tesseract-ocr-deu tesseract-ocr-fra \
        tesseract-ocr-ita tesseract-ocr-por tesseract-ocr-spa \
        tzdata \
    && rm -rf /var/lib/apt/lists/*

ARG UID=1000
ARG GID=1000
RUN groupadd --gid "$GID" buildadmin \
    && useradd --uid "$UID" --gid "$GID" --no-create-home --shell /usr/sbin/nologin buildadmin \
    && mkdir /data \
    && chown "$UID:$GID" /data

COPY --from=builder /app/.venv /app/.venv

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    BUILDADMIN_DATA_DIR=/data \
    TZ=Europe/Athens

USER buildadmin
WORKDIR /data

CMD ["buildadmin"]
