FROM debian:bookworm-slim AS build

ARG MKP224O_REF=master

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        autoconf \
        automake \
        build-essential \
        ca-certificates \
        git \
        libsodium-dev \
        libtool \
        pkg-config \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /src/mkp224o

RUN git clone --depth 1 --branch "${MKP224O_REF}" https://github.com/cathugger/mkp224o.git . \
    && ./autogen.sh \
    && (./configure --enable-amd64-64-24k || ./configure --enable-amd64-51-30k || ./configure) \
    && make -j"$(nproc)"

FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    WORKSPACE=/workspace \
    RUN_MODE=vanity \
    JOB_FILE=/workspace/jobs/jobs.jsonl \
    RESULT_FILE=/workspace/results/results.jsonl \
    POLL_SECONDS=10 \
    CPU_WORKERS=auto \
    FAIL_ON_NO_JOBS=0 \
    VANITY_OUT_DIR=/workspace/out \
    VANITY_COUNT=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        bash \
        ca-certificates \
        libsodium23 \
        procps \
        tini \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /opt/vanity-worker

COPY requirements.txt .
RUN pip install --upgrade pip \
    && pip install -r requirements.txt

COPY --from=build /src/mkp224o/mkp224o /usr/local/bin/mkp224o
COPY app ./app
COPY entrypoint.sh /entrypoint.sh

RUN sed -i 's/\r$//' /entrypoint.sh \
    && chmod +x /entrypoint.sh /usr/local/bin/mkp224o

VOLUME ["/workspace"]

ENTRYPOINT ["/usr/bin/tini", "-s", "--", "/entrypoint.sh"]
