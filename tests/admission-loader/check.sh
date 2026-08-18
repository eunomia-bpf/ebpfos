#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu

root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
temporary=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-admission-loader.XXXXXX")
trap 'rm -rf -- "$temporary"' EXIT HUP INT TERM

uapi_sha256=857b5942a319ed8173277dc17af61a910962173628004c3084c6e2c2adbbdec1
compiler_policy=sha256:3f047e7e85cc06472131e554b46f02d43051add13212b3c66a316ece122b2984
production_policy=sha256:f441c65c5369df94ba5735ae6eadc51ad1cef57f612a6359ed69f147d0a40172
fault_policy=sha256:b3494c4c2e31848703061db9fe6ba60faa3e89fdee3e70befd4c74e3efcfd8b2

printf '%s  %s\n' "$uapi_sha256" "$root/kernel/include/uapi/linux/ebpfos.h" |
	sha256sum -c -
make -s -C "$root/kernel" ARCH=x86 headers_install \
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
