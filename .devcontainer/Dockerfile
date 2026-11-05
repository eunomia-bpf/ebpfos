# syntax=docker/dockerfile:1.7

FROM mcr.microsoft.com/devcontainers/base:ubuntu-24.04

ARG TARGETARCH=amd64
ARG PUEUE_VERSION=4.0.4
ARG PUEUE_AMD64_SHA256=c1b10d7e4e62211075ddd0e1dc3e8cbfc5a43d662cb3be7402a28504e23fcb51
ARG PUEUED_AMD64_SHA256=5afeff6adbafb909e8d54e2caff158e6966c2adffa2c09e60fd631cc51b60390
ARG PUEUE_ARM64_SHA256=759bf5100a51024997111c6913aaf3330a0cdfd893ff552dcf429ae9b5e01e09
ARG PUEUED_ARM64_SHA256=332c5ef74270b64aeaf04894c8c04826f3422eb7d50dbd1a8e0706d74a42f653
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


RUN set -eux; \
    case "${TARGETARCH}" in \
      amd64) arch=x86_64; client="${PUEUE_AMD64_SHA256}"; daemon="${PUEUED_AMD64_SHA256}" ;; \
      arm64) arch=aarch64; client="${PUEUE_ARM64_SHA256}"; daemon="${PUEUED_ARM64_SHA256}" ;; \
      *) echo "unsupported architecture: ${TARGETARCH}" >&2; exit 2 ;; \
    esac; \
    for name in pueue pueued; do \
      curl -fsSL "https://github.com/Nukesor/pueue/releases/download/v${PUEUE_VERSION}/${name}-${arch}-unknown-linux-musl" -o "/tmp/${name}"; \
      if [ "$name" = pueue ]; then expected="$client"; else expected="$daemon"; fi; \
      printf '%s  %s\n' "$expected" "/tmp/${name}" | sha256sum -c -; \
      install -m 0755 "/tmp/${name}" "/usr/local/bin/${name}"; \
      rm -f "/tmp/${name}"; \
    done
