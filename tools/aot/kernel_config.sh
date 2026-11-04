# SPDX-License-Identifier: MIT
# Shared configuration selection for the kernel image build entry points.
# ROOT and KERNEL name their existing inputs; OUT and fresh are caller results.
kernel_config() {
 OUT=${KERNEL_OUT:-"/workspaces/${LANE:-IMAGE}-inputs/build"}
 case "$OUT" in
  /*) ;;
  *) OUT="$ROOT/$OUT" ;;
 esac
 mkdir -p "$OUT"
 # Reuse supplied configurations; only explicit extra fragments modify them.
 fresh=
 if [ ! -f "$OUT/.config" ]; then
  fresh=1
  make -C "$KERNEL" O="$OUT" "$1"
  shift
  "$KERNEL/scripts/kconfig/merge_config.sh" -m -O "$OUT" "$OUT/.config" "$@" ${EXTRA_CONFIG:-}
 elif [ -n "${EXTRA_CONFIG:-}" ]; then
  "$KERNEL/scripts/kconfig/merge_config.sh" -m -O "$OUT" "$OUT/.config" ${EXTRA_CONFIG}
 fi
 make -C "$KERNEL" O="$OUT" olddefconfig
}
