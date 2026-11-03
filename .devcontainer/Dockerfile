# syntax=docker/dockerfile:1.7

FROM mcr.microsoft.com/devcontainers/base:ubuntu-24.04

ARG TARGETARCH=amd64
ARG AGENTSIGHT_VERSION=1.0.24
ARG AGENTSIGHT_AMD64_SHA256=b24039667c99a285856abc0c7a5dd60242f9dfd4eff75bf4b16935bc4c782a92
ARG AGENTSIGHT_ARM64_SHA256=1f14f8ae5e4f0834b58664b5d37389f8f8d419de06440b2555c1013fc53cdfce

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
      amd64) asset=agentsight-x86_64; expected="${AGENTSIGHT_AMD64_SHA256}" ;; \
      arm64) asset=agentsight-aarch64; expected="${AGENTSIGHT_ARM64_SHA256}" ;; \
      *) echo "unsupported architecture: ${TARGETARCH}" >&2; exit 2 ;; \
    esac; \
    curl -fsSL \
      "https://github.com/eunomia-bpf/agentsight/releases/download/v${AGENTSIGHT_VERSION}/${asset}" \
      -o /tmp/agentsight; \
    printf '%s  %s\n' "${expected}" /tmp/agentsight | sha256sum -c -; \
    install -m 0755 /tmp/agentsight /usr/local/bin/agentsight; \
    rm -f /tmp/agentsight; \
    mkdir -p /run/secrets/ebpfos
