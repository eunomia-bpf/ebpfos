# syntax=docker/dockerfile:1.7

FROM mcr.microsoft.com/devcontainers/base:ubuntu-24.04

ARG TARGETARCH=amd64
ARG PUEUE_VERSION=4.0.4
ARG AGENTSIGHT_VERSION=1.0.24

RUN apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
        autoconf \
        automake \
        bc \
        binutils-dev \
        bison \
        build-essential \
        busybox-static \
        ca-certificates \
        clang \
        cmake \
        cpio \
        curl \
        dwarves \
        file \
        flex \
        gawk \
        git \
        jq \
        kmod \
        libcap-dev \
        libclang-18-dev \
        libdw-dev \
        libelf-dev \
        libiberty-dev \
        libncurses-dev \
        libssl-dev \
        libtraceevent-dev \
        libudev-dev \
        libzstd-dev \
        lld \
        llvm \
        llvm-18-dev \
        musl-tools \
        ninja-build \
        openjdk-21-jre-headless \
        openssh-client \
        pkg-config \
        python3 \
        python3-jsonschema \
        python3-pip \
        python3-pyelftools \
        python3-venv \
        qemu-system-x86 \
        qemu-utils \
        rsync \
        shellcheck \
        unzip \
        xz-utils \
        zlib1g-dev \
    && rm -rf /var/lib/apt/lists/*

RUN set -eux; \
    case "${TARGETARCH}" in \
      amd64) asset=agentsight-x86_64 ;; \
      arm64) asset=agentsight-aarch64 ;; \
      *) echo "unsupported architecture: ${TARGETARCH}" >&2; exit 2 ;; \
    esac; \
    curl -fsSL \
      "https://github.com/eunomia-bpf/agentsight/releases/download/v${AGENTSIGHT_VERSION}/${asset}" \
      -o /tmp/agentsight; \
    install -m 0755 /tmp/agentsight /usr/local/bin/agentsight; \
    rm -f /tmp/agentsight; \
    mkdir -p /run/secrets/ebpfos


RUN set -eux; \
    case "${TARGETARCH}" in \
      amd64) arch=x86_64 ;; \
      arm64) arch=aarch64 ;; \
      *) echo "unsupported architecture: ${TARGETARCH}" >&2; exit 2 ;; \
    esac; \
    for name in pueue pueued; do \
      curl -fsSL "https://github.com/Nukesor/pueue/releases/download/v${PUEUE_VERSION}/${name}-${arch}-unknown-linux-musl" -o "/tmp/${name}"; \
      install -m 0755 "/tmp/${name}" "/usr/local/bin/${name}"; \
      rm -f "/tmp/${name}"; \
    done
