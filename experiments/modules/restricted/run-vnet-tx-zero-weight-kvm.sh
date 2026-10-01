#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
M3_TX_ZERO_WEIGHT=1 \
M3_PROVIDER=${M3_PROVIDER:-"$ROOT/results/m3-vnet-tx-provider-20261001/restricted.bpf.o"} \
M3_RUN=${M3_RUN:-"$ROOT/results/m3-vnet-tx-zero-weight-$(date -u +%Y%m%dT%H%M%SZ)"} \
exec sh "$ROOT/experiments/modules/restricted/run-vnet-rx-kvm.sh"
