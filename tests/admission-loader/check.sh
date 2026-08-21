#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu

root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
temporary=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-admission-loader.XXXXXX")
trap 'rm -rf -- "$temporary"' EXIT HUP INT TERM

uapi_sha256=b7511e2e53baa0d8a96d53b1c4b327c048650cd114a154757ffe127b9feead44
compiler_policy=sha256:ff90f2d1a696813feba062600d9c833ecb7d6508bab7718aef0a0ec255bb45fb
production_policy=sha256:05528b7df3706a6ecc4c2168c01cbad8d5353e9c46ab3e482763df0b225f278a
fault_policy=sha256:1ca7380e3f5de4cbdbf24142995b982dd0c756967ebcd9a09898a954aafd6dbc

printf '%s  %s\n' "$uapi_sha256" "$root/kernel/include/uapi/linux/ebpfos.h" |
	sha256sum -c -
make -s -C "$root/kernel" O="$temporary/kernel-build" ARCH=x86 headers_install \
	INSTALL_HDR_PATH="$temporary/headers"

export PYTHONDONTWRITEBYTECODE=1
python3 "$root/tools/component-gen/component_gen.py" package \
	"$root/contracts/file-provider.json" \
	--policy "$root/contracts/policy/file-provider-admission.json" \
	--expected-policy-hash "$compiler_policy" \
	--runtime-policy "$root/contracts/policy/file-provider-runtime-production.json" \
	--expected-runtime-policy-hash "$production_policy" \
	--source-root "$root" --output-dir "$temporary/production" >/dev/null
python3 "$root/tools/component-gen/component_gen.py" package \
	"$root/contracts/file-provider.json" \
	--policy "$root/contracts/policy/file-provider-admission.json" \
	--expected-policy-hash "$compiler_policy" \
	--runtime-policy "$root/contracts/policy/file-provider-runtime-fault-test.json" \
	--expected-runtime-policy-hash "$fault_policy" \
	--source-root "$root" --output-dir "$temporary/fault-test" >/dev/null

common_flags="-std=c11 -D_GNU_SOURCE -D_DEFAULT_SOURCE -Wall -Wextra -Werror"
# shellcheck disable=SC2086
${CC:-cc} $common_flags -D__EXPORTED_HEADERS__ \
	-I"$root/kernel/include/uapi" -I"$root/cmd" \
	"$root/cmd/ebpfos-package-load.c" "$root/cmd/ebpfos-package.c" \
	"$root/cmd/ebpfos-json.c" "$root/cmd/ebpfos-sha256.c" \
	"$root/cmd/ebpfos-elf.c" -o "$temporary/loader-dynamic"
# shellcheck disable=SC2086
${STATIC_CC:-musl-gcc} -static -Os $common_flags \
	-I"$temporary/headers/include" -I"$root/cmd" \
	"$root/cmd/ebpfos-package-load.c" "$root/cmd/ebpfos-package.c" \
	"$root/cmd/ebpfos-json.c" "$root/cmd/ebpfos-sha256.c" \
	"$root/cmd/ebpfos-elf.c" -o "$temporary/loader-static"

# shellcheck disable=SC2086
${CC:-cc} $common_flags -I"$root/cmd" \
	"$root/tests/admission-loader/sha256-test.c" \
	"$root/cmd/ebpfos-sha256.c" -o "$temporary/sha256-test"
"$temporary/sha256-test"
# shellcheck disable=SC2086
${STATIC_CC:-musl-gcc} -static $common_flags \
	-I"$temporary/headers/include" -I"$root/cmd" \
	"$root/tests/admission-loader/api-test.c" \
	"$root/cmd/ebpfos-package.c" "$root/cmd/ebpfos-json.c" \
	"$root/cmd/ebpfos-sha256.c" "$root/cmd/ebpfos-elf.c" \
	-o "$temporary/api-test"
"$temporary/api-test"

python3 "$root/tests/admission-loader/test_loader.py" \
	--loader "$temporary/loader-static" \
	--production "$temporary/production" \
	--fault-test "$temporary/fault-test"

file "$temporary/loader-static" | grep -q 'statically linked'
