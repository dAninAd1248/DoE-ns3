FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    NS3_ENABLE_ANIMATION=no \
    VIRTUAL_ENV=/opt/venv \
    PATH="/opt/venv/bin:${PATH}"

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        build-essential \
        ca-certificates \
        cmake \
        libeigen3-dev \
        libgsl-dev \
        libsqlite3-dev \
        libxml2-dev \
        ninja-build \
        python3-dev \
        python3-venv \
        tshark \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 10001 --shell /usr/sbin/nologin app \
    && mkdir -p /opt/venv \
    && chown app:app /opt/venv

WORKDIR /app
COPY --chown=app:app . /app
RUN chown app:app /app

USER app

RUN python3 -m venv "${VIRTUAL_ENV}" \
    && pip install --no-cache-dir --retries 5 --timeout 120 -r DoEProj/requirements.txt \
    && ./ns3 configure \
        --disable-gtk \
        --disable-examples \
        --disable-tests \
        --enable-modules "doe;mobility;point-to-point" \
        --enable-python-bindings \
    && ./ns3 build -j 1 \
    && mkdir -p \
        DoEProj/appFileExecutionTestLogs \
        DoEProj/NetworkGraphs \
        DoEProj/SubProcessLogs \
        DoEProj/pcapFiles

RUN mkdir -p DoEProj/pcapFiles/AttackerController

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
    CMD python -c "import os; from urllib.request import urlopen; urlopen('http://127.0.0.1:' + os.getenv('PORT', '8000') + '/api/v1/system/health', timeout=3)"

CMD ["sh", "-c", "exec uvicorn DoEProj.backend.main:app --host 0.0.0.0 --port \"${PORT:-8000}\""]
