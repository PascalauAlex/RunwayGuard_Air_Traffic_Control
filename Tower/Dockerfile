# Tower: TowerService (gateway -> tower). One image, three containers (NODE_ID differs).
FROM python:3.14-slim

# uv, copied from the official image (you can pin a version, e.g. uv:0.14.0)
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

# Dependencies first: this layer is rebuilt only when pyproject.toml / uv.lock change
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY src ./src
WORKDIR /app/src

EXPOSE 50061
CMD ["python", "app.py"]
