# syntax=docker/dockerfile:1
# Imagem base com versão fixa (nunca latest).
FROM python:3.12.7-slim-bookworm AS builder
WORKDIR /build
# Copia apenas o necessário para construir o wheel.
COPY pyproject.toml ./
COPY src ./src
RUN pip wheel --no-cache-dir --no-deps --wheel-dir /wheels .

FROM python:3.12.7-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1
# Usuário não-root.
RUN groupadd --system --gid 10001 app \
    && useradd --system --uid 10001 --gid app --home-dir /home/app --create-home app
COPY --from=builder /wheels /wheels
RUN pip install /wheels/*.whl \
    && rm -rf /wheels
# Diretório de trabalho para montar os dados de entrada/saída via volume.
WORKDIR /data
USER app
ENTRYPOINT ["data-audit"]
CMD ["--help"]
# HEALTHCHECK não declarado: a ferramenta é CLI sem endpoint de saúde.
