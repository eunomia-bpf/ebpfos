#!/bin/sh
# SPDX-License-Identifier: GPL-2.0
# Randomized native differentials for what the P lifter and the U lifts do.
#
# Each test builds its pass, runs it on exact x86 inline-asm templates, then
# executes the original template and the lifted IR natively in userspace over
# random inputs and reports the failing input on divergence.  Host/userspace
# only, no KVM.
#
# The per-opcode tests are the siblings of plan/test_asm_lifter.py: it holds
# the core opcode set, each test_asm_<op>.py is the differential for one later
# lift (xchg, div64, GS memory, ...).  A new lift lands with its own test and
# is added here, so lifting an opcode without a differential is a visible miss
# rather than a silent gap in the aggregate.  whole_kernel/test_cut.py and
# test_native_globals.py cover U's direct-call cut and native-section imports;
# plan/test_loop_steps.py and plan/test_dead_stackframes.py cover P's
# resumable scalar-loop cut and stack restore.
set -eu
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
# plan/test.py does `from plan import ...`, which needs the componentizer dir
# on sys.path regardless of the caller's cwd.
PYTHONPATH="$here${PYTHONPATH:+:$PYTHONPATH}"; export PYTHONPATH
failed=0
tests="
plan/test_asm_lifter.py
plan/test_asm_volatile_move.py
plan/test_asm_adc.py
plan/test_asm_cmpxchg.py
plan/test_asm_dead_lea.py
plan/test_asm_div64.py
plan/test_asm_gs_load.py
plan/test_asm_gs_memory.py
plan/test_asm_gs_unary.py
plan/test_asm_memory_flag.py
plan/test_asm_memory_move.py
plan/test_asm_memory_rmw.py
plan/test_asm_mul64.py
plan/test_asm_user_read.py
plan/test_asm_xadd.py
plan/test_asm_xadd16.py
plan/test_asm_xchg.py
sections/test.py
sections/test_alternative.py
plan/test_dead_stackframes.py
plan/test_loop_steps.py
test_abi_static_alloca.py
test_abi_frame_types.py
plan/test.py
imports/test_machine_lower.py
whole_kernel/test_cut.py
test_native_globals.py
"
for test in $tests; do
	if python3 "$here/$test"; then
		:
	else
		echo "DIFFERENTIAL_FAIL $test"
		failed=1
	fi
done
# plan/test_call_abi_pack.py builds a whole fixture module, runs the original
# and the frame-packed IR under lli, and emits BPF ELF; it needs its plugin
# compiled first (the command documented in plan/README.md).
abi_pack=$(mktemp -d "${TMPDIR:-/tmp}/p-abi-pack.XXXXXX")
if clang++ -fPIC -shared -O2 -Wall -Wextra -Werror -Wno-unused-parameter \
	"$here/plan/call_abi_pack.cpp" -o "$abi_pack/call-abi-pack.so" \
	$(llvm-config --cxxflags --ldflags --libs core passes) -Wl,-z,defs \
	&& python3 "$here/plan/test_call_abi_pack.py" --plugin "$abi_pack/call-abi-pack.so"; then
	:
else
	echo "DIFFERENTIAL_FAIL plan/test_call_abi_pack.py"
	failed=1
fi
rm -rf "$abi_pack"
[ "$failed" -eq 0 ] && echo "DIFFERENTIALS_PASS"
exit "$failed"
