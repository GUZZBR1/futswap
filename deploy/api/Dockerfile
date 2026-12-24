FROM python:3.12-slim
RUN pip install --no-cache-dir uv==0.11.7
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY api ./api
COPY harness ./harness
COPY workers ./workers
COPY assets ./assets
# os clipes ficam fora do git: só o publicar.sh os traz, e o start.sh os guarda no volume
COPY artifact[s] ./artifacts
COPY deploy/api/start.sh /start.sh
ENV PATH=/app/.venv/bin:$PATH
EXPOSE 8000
CMD ["sh", "/start.sh"]
