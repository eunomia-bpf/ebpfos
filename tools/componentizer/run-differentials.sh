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
plan/test_section_machine_order.py
sections/test.py
sections/test_alternative.py
plan/test_dead_stackframes.py
plan/test_loop_steps.py
plan/test_loop_route_entry.py
plan/test_loop_iterators.py
plan/test_loop_nested_iterators.py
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

# indirect/test_cut_callbacks.py drives the whole-LTO splitter (whole_kernel/
# split.cpp, the frozen/upstream splitter) and the indirect and ABI pass
# plugins; build all three from tracked sources, then run the four callback
# entries.  The splitter needs --cut-native-callees/--native-btf-functions/
# --wide-abi-fallback, all present in the tracked split.cpp.
cut_cb=$(mktemp -d "${TMPDIR:-/tmp}/p-cut-cb.XXXXXX")
if clang++ -g -rdynamic "$here/whole_kernel/split.cpp" -o "$cut_cb/split" \
	$(llvm-config --cxxflags --ldflags --libs core irreader bitwriter transformutils ipo) -Wl,-z,defs \
	&& clang++ -fPIC -shared "$here/indirect/pass.cpp" -o "$cut_cb/indirect.so" \
	$(llvm-config --cxxflags --ldflags --libs core passes) -Wl,-z,defs \
	&& clang++ -fPIC -shared "$here/arena_abi_pass.cpp" -o "$cut_cb/abi.so" \
	$(llvm-config --cxxflags --ldflags --libs core passes) -Wl,-z,defs \
	&& python3 "$here/indirect/test_cut_callbacks.py" \
	--splitter "$cut_cb/split" --plugin "$cut_cb/indirect.so" \
	--abi-plugin "$cut_cb/abi.so"; then
	:
else
	echo "DIFFERENTIAL_FAIL indirect/test_cut_callbacks.py"
	failed=1
fi
rm -rf "$cut_cb"

# tests/run-foreign-handles.sh lowers the mapped foreign-field accesses and
# rejects an unmapped read under opt, emitting a BPF object.  It builds its
# own plugin from tracked sources into the output directory.
foreign=$(mktemp -d "${TMPDIR:-/tmp}/p-foreign.XXXXXX")
if sh "$here/tests/run-foreign-handles.sh" "$foreign" >/dev/null; then
	:
else
	echo "DIFFERENTIAL_FAIL tests/run-foreign-handles.sh"
	failed=1
fi
rm -rf "$foreign"

# component_link/test-link.sh builds the component linker from tracked sources
# and drives it over real bitcode: rejects an untyped member and an invalid
# component import, links scalar/static/component/entry graphs and emits BPF
# objects.  It writes into its own .build scratch directory.
if sh "$here/component_link/test-link.sh" >/dev/null; then
	:
else
	echo "DIFFERENTIAL_FAIL component_link/test-link.sh"
	failed=1
fi
# component_link, function_route, migrate, discovery, plan and entry_inline host
# differentials: build the C++ component linker, the route-entry/native-ABI
# plugins, the version pass, the E2/P ownership+inventory passes, the discovery
# binary and the x86 koperation pass, then drive each tracked test over real
# Clang IR/bitcode/BTF (and a couple that ctypes-execute emitted entries).
# These are the declared host diagnostics of component_link/README.md and
# function_route/README.md; without them those tracked tests are never run by
# the aggregate.  Host/userspace only, no KVM.
host_cpp=$(mktemp -d "${TMPDIR:-/tmp}/p-host-cpp.XXXXXX")
host_ok=1
sh "$here/component_link/build.sh" "$host_cpp/link" >/dev/null 2>&1 || host_ok=0
sh "$here/../ownership/build-btf-tools.sh" "$host_cpp" >/dev/null 2>&1 || host_ok=0
# The pre-f4cac25b linker predates both f4cac25b's signature-referenced
# interface-version checks and d3d7c33a's replacement-result preservation, so
# it is the control for test-interface-records.py (unchanged used layout) and
# test-import-returned.py (inferred native returned argument).
git -C "$here/../.." show f4cac25b^:tools/componentizer/component_link/link.cpp > "$host_cpp/before-link.cpp" 2>/dev/null || host_ok=0
clang++ -I"$here/../../kernel/tools/lib" -I"$here/component_link" "$host_cpp/before-link.cpp" "$here/../ownership/btf_model.cpp" -o "$host_cpp/before-link" \
	$(llvm-config --cxxflags --ldflags --libs core irreader bitwriter transformutils ipo linker passes) -Wall -Wextra -Wno-unused-parameter -Wl,-z,defs -l:libbpf.so.1 -lelf -lz >/dev/null 2>&1 || host_ok=0
sh "$here/migrate/build-version-pass.sh" "$host_cpp/versions" >/dev/null 2>&1 || host_ok=0
sh "$here/../ownership/build-ir-pass.sh" "$host_cpp/ownership.so" >/dev/null 2>&1 || host_ok=0
sh "$here/plan/build.sh" "$host_cpp/inventory.so" >/dev/null 2>&1 || host_ok=0
sh "$here/discovery/build.sh" "$host_cpp/discover" >/dev/null 2>&1 || host_ok=0
clang++ -std=c++17 -fPIC -shared "$here/plan/x86_ir_pass.cpp" -o "$host_cpp/x86_ir.so" \
	$(llvm-config --cxxflags --ldflags --libs core passes) >/dev/null 2>&1 || host_ok=0
# split.cpp (U's native cut) and indirect/pass.cpp (I's candidate/dispatch
# passes) are what test-cut-imports.py, test-units.py and test_route_slot.py
# drive; the slot test loads the indirect pass under the name slot-dispatch.so.
clang++ -g -rdynamic "$here/whole_kernel/split.cpp" -o "$host_cpp/split" \
	$(llvm-config --cxxflags --ldflags --libs core irreader bitwriter transformutils ipo) -Wl,-z,defs >/dev/null 2>&1 || host_ok=0
clang++ -fPIC -shared "$here/indirect/pass.cpp" -o "$host_cpp/indirect.so" \
	$(llvm-config --cxxflags --ldflags --libs core passes) -Wl,-z,defs >/dev/null 2>&1 || host_ok=0
sh "$here/imports/build-lower.sh" "$host_cpp/bound.so" >/dev/null 2>&1 || host_ok=0
# loop_steps.cpp is the p-loop-steps resumable-step pass that the resumable
# slot test folds into the slot entries.
clang++ -fPIC -shared "$here/plan/loop_steps.cpp" -o "$host_cpp/loops.so" \
	$(llvm-config --cxxflags --ldflags --libs core passes analysis) -Wl,-z,defs >/dev/null 2>&1 || host_ok=0
# component_link/scope_inventory.cpp is the scope-inventory binary that
# test-scope-effects.py drives to inventory paired preemption scope sites.
clang++ "$here/component_link/scope_inventory.cpp" -o "$host_cpp/scope-inventory" \
	$(llvm-config --cxxflags --ldflags --libs core irreader) -Wall -Wextra -Werror \
	-Wno-unused-parameter -Wl,-z,defs >/dev/null 2>&1 || host_ok=0
# imports/entry_context.cpp, imports/machine.cpp and plan/entry_root/pass.cpp
# are the caller-context, per-CPU-counter and diagnostic pointer-root passes
# the corresponding host fixtures load by plugin path.
clang++ -std=c++17 -fPIC -shared "$here/imports/entry_context.cpp" -o "$host_cpp/entry_context.so" \
	$(llvm-config --cxxflags --ldflags --libs core passes) -Wl,-z,defs >/dev/null 2>&1 || host_ok=0
clang++ -std=c++17 -fPIC -shared "$here/imports/machine.cpp" -o "$host_cpp/machine.so" \
	$(llvm-config --cxxflags --ldflags --libs core passes) -Wl,-z,defs >/dev/null 2>&1 || host_ok=0
# 5742948e added native_section.h so u-machine-imports sees the preemption
# storage section; test-preempt-binding.py uses the pre-5742948e machine.cpp as
# a control that fails to compile bound IR only when the producer binds early.
git -C "$here/../.." show 5742948e^:tools/componentizer/imports/machine.cpp > "$host_cpp/before-machine.cpp" 2>/dev/null || host_ok=0
clang++ -std=c++17 -fPIC -shared "$host_cpp/before-machine.cpp" -o "$host_cpp/before-machine.so" \
	$(llvm-config --cxxflags --ldflags --libs core passes) -Wl,-z,defs >/dev/null 2>&1 || host_ok=0
clang++ -std=c++17 -fPIC -shared "$here/plan/entry_root/pass.cpp" "$here/plan/entry_root/pointer_graph.cpp" -o "$host_cpp/entry_root.so" \
	$(llvm-config --cxxflags --ldflags --libs core passes) -Wl,-z,defs >/dev/null 2>&1 || host_ok=0
# component_link/subprograms.cpp is the ebpfos-component-subprograms pass that
# test-private-subprograms.py drives over MC-lowered private helper symbols.
clang++ -std=c++17 -fPIC -shared "$here/component_link/subprograms.cpp" -o "$host_cpp/subprograms.so" \
	$(llvm-config --cxxflags --ldflags --libs core passes) -Wl,-z,defs >/dev/null 2>&1 || host_ok=0
# arena_abi_pass.cpp is the checked-context/ABI pass test-native-context.py
# drives over real wide/byval/scalar C++ entries.
clang++ -std=c++17 -fPIC -shared "$here/arena_abi_pass.cpp" -o "$host_cpp/abi.so" \
	$(llvm-config --cxxflags --ldflags --libs core passes) -Wl,-z,defs >/dev/null 2>&1 || host_ok=0
# The optimized private-result regression also needs the existing late
# ABI debug pass to describe callable visibility after fault lowering.
clang++ -std=c++17 -fPIC -shared "$here/abi_debug_pass.cpp" -o "$host_cpp/abi-debug.so" \
	$(llvm-config --cxxflags --ldflags --libs core passes) -Wl,-z,defs >/dev/null 2>&1 || host_ok=0
# indirect/native_identity.cpp is the host native/LTO link-order identity
# checker that indirect/test_native_identity.py drives.
sh "$here/indirect/build-native-identity.sh" "$host_cpp/native-identity" >/dev/null 2>&1 || host_ok=0
# indirect/module_asm.cpp is the ebpfos-module-asm-return pass that
# indirect/test-module-asm.py and indirect/test-runtime-constants.py load.
clang++ -O2 -shared -fPIC "$here/indirect/module_asm.cpp" -o "$host_cpp/module_asm.so" \
	$(llvm-config --cxxflags --ldflags --libs core passes mc mcparser mcdisassembler object irreader bitwriter --system-libs) -Wl,-z,defs >/dev/null 2>&1 || host_ok=0
# btf_type_pass.cpp is the ebpfos-btf-types recovery pass that
# indirect/test_typed_imports.py loads as its BTF plugin.
sh "$here/build-btf-types.sh" "$host_cpp" >/dev/null 2>&1 || host_ok=0
bash "$here/function_route/build-compiler.sh" "$host_cpp/route" >/dev/null 2>&1 || :
cp "$host_cpp/indirect.so" "$host_cpp/route/slot-dispatch.so" 2>/dev/null || :
# plan/test_source_caller.py loads route_entry/route_binding plus the p-x86
# lifter from one plugin dir, so expose the already-built lifter under that
# name alongside the route plugins.
cp "$host_cpp/x86_ir.so" "$host_cpp/route/lifter.so" 2>/dev/null || :
{ [ -f "$host_cpp/route/route_entry.so" ] && [ -f "$host_cpp/route/route_native_abi.so" ] && [ -f "$host_cpp/route/route_slot.so" ] && [ -f "$host_cpp/route/route_binding.so" ] && [ -f "$host_cpp/route/route_publish.so" ] && [ -f "$host_cpp/entry_context.so" ] && [ -f "$host_cpp/machine.so" ] && [ -f "$host_cpp/entry_root.so" ]; } || host_ok=0
if [ "$host_ok" -eq 1 ]; then
	run_host() {
		host_test=$1; shift
		if PYTHONPATH="$here${PYTHONPATH:+:$PYTHONPATH}" python3 "$here/$host_test" "$@"; then
			:
		else
			echo "DIFFERENTIAL_FAIL $host_test"
			failed=1
		fi
	}
	route_test() {
		route_name=$1
		if ROUTE_PLUGIN_DIR="$host_cpp/route" ROUTE_ABI_PLUGIN="$host_cpp/abi.so" \
		   PYTHONPATH="$here${PYTHONPATH:+:$PYTHONPATH}" python3 "$here/$route_name"; then
			:
		else
			echo "DIFFERENTIAL_FAIL $route_name"
			failed=1
		fi
	}
	entry_root() {
		for entry_test in "$here"/plan/entry_root/test_*.py; do
			run_host "plan/entry_root/$(basename "$entry_test")" "$host_cpp/entry_root.so"
		done
	}
	run_host component_link/test-plan.py --linker "$host_cpp/link"
	run_host component_link/test-image.py --linker "$host_cpp/link" --btf-versions "$host_cpp/btf-versions"
	run_host component_link/test-packages.py --linker "$host_cpp/link" --btf-versions "$host_cpp/btf-versions"
	run_host component_link/test-entries.py --linker "$host_cpp/link" --entry-plugin "$host_cpp/route/route_entry.so"
	run_host migrate/test_version_pass.py "$host_cpp/versions"
	run_host plan/entry_inline/test_retained_scopes.py
	run_host plan/test_koperation_data.py --plugin "$host_cpp/x86_ir.so"
	run_host plan/test_koperation_frontier.py --plugin "$host_cpp/x86_ir.so"
	run_host plan/test_koperation_btf.py
	run_host discovery/test_discover.py "$host_cpp/discover" "$host_cpp/ownership.so" "$host_cpp/inventory.so" "$host_cpp/field-ownership"
	# plan/test_loop_large_iterators.py drives the same p-loop-iterators pass
	# over two-level stock iterators at full-span boundaries; the plugin is the
	# loops.so built above.
	P_LARGE_LOOP_PLUGIN="$host_cpp/loops.so" run_host plan/test_loop_large_iterators.py
	# plan/test_loop_graph_steps.py drives p-loop-steps (loops.so) over
	# multi-header continuation state and retained volatile-pointer snapshots.
	P_GRAPH_PLUGIN="$host_cpp/loops.so" run_host plan/test_loop_graph_steps.py
	# plan/test_memcpy_loops.py drives the p-x86-lower pass (x86_ir.so) over
	# native memcpy loop expansion and compares guard bytes on the host.
	P_MEMCPY_PLUGIN="$host_cpp/x86_ir.so" run_host plan/test_memcpy_loops.py
	P_DYNAMIC_GS_PLUGIN="$host_cpp/x86_ir.so" run_host plan/test_asm_dynamic_gs.py
	P_NARROW_MOV_PLUGIN="$host_cpp/x86_ir.so" P_NARROW_MOV_MACHINE_PLUGIN="$host_cpp/machine.so" run_host plan/test_asm_narrow_move.py
	P_BIT_TEST_PLUGIN="$host_cpp/x86_ir.so" run_host plan/test_asm_bit_test.py
	P_STOS_PLUGIN="$host_cpp/x86_ir.so" run_host plan/test_asm_string_store.py
	# plan/test_memset_loops.py is the memset sibling, driving the same
	# p-x86-lower pass over native memset loop expansion.
	P_MEMSET_PLUGIN="$host_cpp/x86_ir.so" run_host plan/test_memset_loops.py
	P_IRQ_PLUGIN="$host_cpp/x86_ir.so" run_host plan/test_asm_irq_regions.py
	P_PAUSE_PLUGIN="$host_cpp/x86_ir.so" run_host plan/test_asm_pause.py
	if ROUTE_ENTRY_PLUGIN="$host_cpp/route/route_entry.so" \
	   PYTHONPATH="$here${PYTHONPATH:+:$PYTHONPATH}" python3 "$here/function_route/test_route_entry.py"; then
		:
	else
		echo "DIFFERENTIAL_FAIL function_route/test_route_entry.py"
		failed=1
	fi
	run_host component_link/test-cut-imports.py --linker "$host_cpp/link" --splitter "$host_cpp/split" --indirect-plugin "$host_cpp/indirect.so" --btf-versions "$host_cpp/btf-versions"
	run_host component_link/test-units.py --linker "$host_cpp/link" --splitter "$host_cpp/split" --entry-plugin "$host_cpp/route/route_entry.so"
	run_host component_link/test-import-abi.py --linker "$host_cpp/link" --splitter "$host_cpp/split" --btf-versions "$host_cpp/btf-versions" --out "$host_cpp/out/import-abi"
	run_host component_link/test-unit-types.py --linker "$host_cpp/link" --splitter "$host_cpp/split" --out "$host_cpp/out/unit-types"
	run_host component_link/test-slots.py --linker "$host_cpp/link" --splitter "$host_cpp/split" --plugins "$host_cpp/route" --build "$host_cpp/slot-build" --out "$host_cpp/out/slots"
	run_host component_link/test-resumable-units.py --linker "$host_cpp/link" --plugins "$host_cpp/route" --loops "$host_cpp/loops.so" --build "$host_cpp/resumable-build" --out "$host_cpp/out/resumable"
	run_host component_link/test-admission-units.py --linker "$host_cpp/link" --splitter "$host_cpp/split" --plugins "$host_cpp/route" --out "$host_cpp/out/admission-units"
	run_host component_link/test-import-effects.py --linker "$host_cpp/link" --splitter "$host_cpp/split" --out "$host_cpp/out/import-effects"
	run_host component_link/test-unit-constants.py --linker "$host_cpp/link" --splitter "$host_cpp/split" --out "$host_cpp/out/unit-constants"
	run_host component_link/test-unit-pointees.py --linker "$host_cpp/link" --out "$host_cpp/out/unit-pointees"
	run_host component_link/test-unit-passes.py --linker "$host_cpp/link" --splitter "$host_cpp/split" --globals-plugin "$host_cpp/route/route_globals.so" --out "$host_cpp/out/unit-passes"
	run_host component_link/test-scope-policy.py --linker "$host_cpp/link" --build "$host_cpp/scope-build" --plugins "$host_cpp/route" --scope-inventory "$host_cpp/scope-inventory" --out "$host_cpp/out/scope-policy"
	run_host component_link/test-scope-effects.py --inventory "$host_cpp/scope-inventory" --out "$host_cpp/out/scope-effects"
	run_host component_link/test-import-debug.py --linker "$host_cpp/link" --out "$host_cpp/out/import-debug"
	run_host component_link/test-parameter-debug.py --linker "$host_cpp/link" --indirect-plugin "$host_cpp/indirect.so" --abi-plugin "$host_cpp/abi.so" --abi-debug-plugin "$host_cpp/abi-debug.so" --work "$host_cpp/out/parameter-debug-work" --out "$host_cpp/out/parameter-debug"
	run_host component_link/test-percpu-binding.py --globals-plugin "$host_cpp/route/route_globals.so" --machine-plugin "$host_cpp/machine.so" --out "$host_cpp/out/percpu-binding"
	run_host component_link/test-preempt-binding.py --linker "$host_cpp/link" --scope-inventory "$host_cpp/scope-inventory" --globals-plugin "$host_cpp/route/route_globals.so" --machine-plugin "$host_cpp/machine.so" --before-machine "$host_cpp/before-machine.so" --work "$host_cpp/out/preempt-binding-work" --out "$host_cpp/out/preempt-binding"
	run_host component_link/test-cut-components.py --linker "$host_cpp/link" --splitter "$host_cpp/split" --btf-versions "$host_cpp/btf-versions" --out "$host_cpp/out/cut-components"
	run_host component_link/test-linked-btf.py --linker "$host_cpp/link" --btf-versions "$host_cpp/btf-versions" --out "$host_cpp/out/linked-btf"
	run_host component_link/test-interface-records.py --linker "$host_cpp/link" --before "$host_cpp/before-link" --btf-versions "$host_cpp/btf-versions" --work "$host_cpp/out/interface-records-work" --out "$host_cpp/out/interface-records"
	run_host component_link/test-import-returned.py --linker "$host_cpp/link" --splitter "$host_cpp/split" --btf-versions "$host_cpp/btf-versions" --before "$host_cpp/before-link" --work "$host_cpp/out/import-returned-work" --out "$host_cpp/out/import-returned"
	run_host component_link/test-import-nonnull.py --linker "$host_cpp/link" --splitter "$host_cpp/split" --btf-versions "$host_cpp/btf-versions" --work "$host_cpp/out/import-nonnull-work" --out "$host_cpp/out/import-nonnull"
	run_host component_link/test-import-noalias.py --linker "$host_cpp/link" --splitter "$host_cpp/split" --btf-versions "$host_cpp/btf-versions" --work "$host_cpp/out/import-noalias-work" --out "$host_cpp/out/import-noalias"
	run_host component_link/test-collection.py --linker "$host_cpp/link" --btf-versions "$host_cpp/btf-versions" --out "$host_cpp/out/collection"
	run_host component_link/test-retained-members.py --linker "$host_cpp/link" --splitter "$host_cpp/split" --work "$host_cpp/out/retained-members-work" --out "$host_cpp/out/retained-members"
	run_host component_link/test-retained-graph.py --linker "$host_cpp/link" --splitter "$host_cpp/split" --btf-versions "$host_cpp/btf-versions" --work "$host_cpp/out/retained-graph-work" --out "$host_cpp/out/retained-graph"
	run_host component_link/test-indirect-members.py --linker "$host_cpp/link" --splitter "$host_cpp/split" --plugin "$host_cpp/indirect.so" --work "$host_cpp/out/indirect-members-work" --out "$host_cpp/out/indirect-members"
	run_host component_link/test-indirect-imports.py --linker "$host_cpp/link" --splitter "$host_cpp/split" --plugin "$host_cpp/indirect.so" --bound-plugin "$host_cpp/bound.so" --btf-versions "$host_cpp/btf-versions" --work "$host_cpp/out/indirect-imports-work" --out "$host_cpp/out/indirect-imports"
	run_host component_link/test-provider-components.py --linker "$host_cpp/link" --splitter "$host_cpp/split" --indirect-plugin "$host_cpp/indirect.so" --btf-versions "$host_cpp/btf-versions" --work "$host_cpp/out/provider-components-work" --out "$host_cpp/out/provider-components"
	run_host component_link/test-compiled-cut.py --linker "$host_cpp/link" --splitter "$host_cpp/split" --btf-versions "$host_cpp/btf-versions" --work "$host_cpp/out/compiled-cut-work" --out "$host_cpp/out/compiled-cut"
	run_host component_link/test-pointer-units.py --linker "$host_cpp/link" --plugins "$host_cpp/route" --btf-versions "$host_cpp/btf-versions" --out "$host_cpp/out/pointer-units"
	run_host component_link/test-private-subprograms.py --plugin "$host_cpp/subprograms.so" --lifter "$host_cpp/x86_ir.so" --btf-versions "$host_cpp/btf-versions" --build "$host_cpp/out/private-subprograms-work" --out "$host_cpp/out/private-subprograms"
	# plan/test-unified-subprograms.py replays one real cached unit through the
	# prepared per-function recipe with and without the subprograms finalizer
	# (cputime_adjust, the unit whose link failure motivated the finalizer). It
	# needs a prepared unified recipe plus its units table, so it is wired only
	# when a route build has both and the unit is present.
	unified_recipe=
	unified_units=
	unified_source=
	for route_dir in "$here/../../.build"/r-*-route; do
		[ -f "$route_dir/source-config.json" ] || continue
		[ -f "$route_dir/unified/units/functions.tsv" ] || continue
		unified_source=$(awk -F'\t' '$2=="cputime_adjust"{print $NF}' \
			"$route_dir/unified/units/functions.tsv")
		[ -n "$unified_source" ] && [ -f "$unified_source" ] || continue
		unified_recipe="$route_dir/source-config.json"
		unified_units="$route_dir/unified/units/functions.tsv"
		break
	done
	if [ -n "$unified_recipe" ]; then
		run_host component_link/test-unified-subprograms.py --config "$unified_recipe" --units "$unified_units" --function cputime_adjust --plugin "$host_cpp/subprograms.so" --work "$host_cpp/out/unified-subprograms-work" --out "$host_cpp/out/unified-subprograms"
	else
		echo "SKIP component_link/test-unified-subprograms.py (no prepared route recipe)"
	fi
	run_host component_link/test-map-exports.py --linker "$host_cpp/link" --work "$host_cpp/out/map-exports-work" --out "$host_cpp/out/map-exports"
	run_host component_link/test-native-context.py --linker "$host_cpp/link" --plugins "$host_cpp/route" --abi-plugin "$host_cpp/abi.so" --btf-versions "$host_cpp/btf-versions" --work "$host_cpp/out/native-context-work" --out "$host_cpp/out/native-context"
	run_host component_link/test-caller-context.py --linker "$host_cpp/link" --work "$host_cpp/out/caller-context-work" --out "$host_cpp/out/caller-context" --btf-versions "$host_cpp/btf-versions"
	run_host indirect/test_native_identity.py --tool "$host_cpp/native-identity"
	run_host indirect/test-module-asm.py --work "$host_cpp/out/module-asm-work"
	run_host indirect/test-stack-calls.py --work "$host_cpp/out/stack-calls-work" --splitter "$host_cpp/split"
	run_host indirect/test-runtime-constants.py --plugin "$host_cpp/module_asm.so"
	run_host indirect/test_typed_imports.py --indirect-plugin "$host_cpp/indirect.so" --btf-plugin "$host_cpp/btf-types.so"
	run_host whole_kernel/test_cut_result.py --splitter "$host_cpp/split" --abi-plugin "$host_cpp/abi.so" --indirect-plugin "$host_cpp/indirect.so"
	run_host component_link/test-private-storage.py --linker "$host_cpp/link" --plugins "$host_cpp/route" --btf-versions "$host_cpp/btf-versions" --work "$host_cpp/out/private-storage-work" --out "$host_cpp/out/private-storage" --bpftool "$here/../../kernel/tools/bpf/bpftool/bpftool"
	P_CALLER_PLUGINS="$host_cpp/route" run_host plan/test_source_caller.py
	route_test function_route/test_route_binding.py
	route_test function_route/test_route_publish.py
	route_test function_route/test_route_globals.py
	route_test function_route/test_route_slot.py
	route_test function_route/test_btf_bitfields.py
	run_host function_route/test_address_symbols.py --plugin "$host_cpp/route/route_globals.so" --work "$host_cpp/out/address-symbols-work"
	run_host imports/test_entry_context.py "$host_cpp/entry_context.so"
	run_host imports/test_machine_counters.py "$host_cpp/machine.so"
	run_host imports/test_unused_externs.py
	entry_root
	run_host plan/test_global_preflight.py
	run_host plan/test_mc_probe_debug.py
	run_host whole_kernel/test_guest_results.py
	run_host whole_kernel/test_koperation_inputs.py --plugin "$host_cpp/x86_ir.so" --image /workspaces/canonical/20261004-f696333e3/image.bzImage --expected-ids "$here/whole_kernel/koperation-inputs-fixture/expected-ids.tsv" --recorded-data "$here/whole_kernel/koperation-inputs-fixture/recorded"
else
	echo "DIFFERENTIAL_FAIL host C++ builds"
	failed=1
fi
rm -rf "$host_cpp"

[ "$failed" -eq 0 ] && echo "DIFFERENTIALS_PASS"
exit "$failed"
