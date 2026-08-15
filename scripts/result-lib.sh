#!/bin/sh
# SPDX-License-Identifier: MIT
result_begin() {
	: "${RESULTS:?}" "${RUN_ID:?}" "${COMMAND_TEXT:?}"
	case "$RUN_ID" in
		''|.|..|*[!A-Za-z0-9._-]*)
			printf 'invalid result run id: %s\n' "$RUN_ID" >&2
			return 2
			;;
	esac
	RESULT_DIR="$RESULTS/$RUN_ID"
	mkdir -p "$RESULTS"
	if ! mkdir "$RESULT_DIR"; then
		printf 'refusing to overwrite result run: %s\n' "$RESULT_DIR" >&2
		return 2
	fi
	printf '%s\n' "$COMMAND_TEXT" > "$RESULT_DIR/command.txt"
	SCOMMIT=$(git -C "$ROOT" rev-parse HEAD 2>/dev/null || echo unknown)
	SSTATUS=$(git -C "$ROOT" status --porcelain=v1 --untracked-files=normal 2>/dev/null || true)
	if [ -n "$SSTATUS" ]; then SDIRTY=true; else SDIRTY=false; fi
	printf '%s\n' "$SSTATUS" > "$RESULT_DIR/source-status.txt"
	printf '{"repository":"ebpfos","run_id":"%s","commit":"%s","dirty":%s}\n' "$RUN_ID" "$SCOMMIT" "$SDIRTY" > "$RESULT_DIR/source.json"
	KCOMMIT=$(git -C "$KERNEL" rev-parse HEAD 2>/dev/null || echo unknown)
	KSTATUS=$(git -C "$KERNEL" status --porcelain=v1 --untracked-files=normal 2>/dev/null || true)
	if [ -n "$KSTATUS" ]; then KDIRTY=true; else KDIRTY=false; fi
	printf '%s\n' "$KSTATUS" > "$RESULT_DIR/kernel-status.txt"
	if [ -f "${KERNEL_OUT:-}/include/config/kernel.release" ]; then
		KRELEASE=$(tr -d '\n' < "$KERNEL_OUT/include/config/kernel.release")
	else
		KRELEASE=unknown
	fi
	printf '{"commit":"%s","release":"%s","dirty":%s}\n' "$KCOMMIT" "$KRELEASE" "$KDIRTY" > "$RESULT_DIR/kernel.json"
	if [ -f "${IMAGE:-}" ] && [ -f "${INITRD:-}" ]; then
		IMAGE_SHA=$(sha256sum "$IMAGE" | awk '{print $1}')
		INITRD_SHA=$(sha256sum "$INITRD" | awk '{print $1}')
		printf '{"kernel_image_sha256":"%s","initramfs_sha256":"%s"}\n' \
			"$IMAGE_SHA" "$INITRD_SHA" > "$RESULT_DIR/artifacts.json"
	else
		printf '{}\n' > "$RESULT_DIR/artifacts.json"
	fi
	if [ -f "${KERNEL_OUT:-}/.config" ]; then cp "$KERNEL_OUT/.config" "$RESULT_DIR/config"; else : > "$RESULT_DIR/config"; fi
	: > "$RESULT_DIR/stdout.log"; : > "$RESULT_DIR/stderr.log"
}
result_finish() { state=$1; code=$2; reason=${3:-}; printf '{"state":"%s","exit_code":%s,"reason":"%s"}\n' "$state" "$code" "$reason" > "$RESULT_DIR/status.json"; }
