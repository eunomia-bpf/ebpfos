# Reproduce the code and admission checks

Use LLVM/Clang 18 and the matching RT build
`.build/rt-scheduler-frontier-20261015-07`; hashes are in `identities.csv`.
Read the actual existing image and libbpf archive in place. Do not copy
canonical whole-kernel IR, BTF or images. The selected component bitcode is
a derived 22.8 MB input. Each invocation needs a fresh guest directory.
Commands below are from the repository root and collect no timings.

1. `python3 experiments/proto/archive/performance/sched-machine-path/run.py --out results/NEW-RUN --build --form base`
   builds the dump utility and performs ordinary load-only KVM admission.
2. Build `tools/componentizer/idioms/shared_scalar_calls.cpp` as an LLVM
   plugin: `clang++-18 -shared -fPIC -O2 $(llvm-config-18 --cxxflags --ldflags --libs core passes) -std=c++17 tools/componentizer/idioms/shared_scalar_calls.cpp -o results/NEW-RUN/work/scalar.so`.
3. Build `bind.cpp` with LLVM IRReader/BitWriter, RT's matching libbpf headers
   and static archive, `-I.`, kernel tools/uapi headers and `-lelf -lz -lzstd`.
   Run `bind component-final.bc MATCHING-RT-vmlinux bound.bc` using paths in
   the new work directory. It checks the existing unsigned64(unsigned64)
   prototype and adds that real descriptor to the authoritative table.
4. `opt-18 -load-pass-plugin=results/NEW-RUN/work/scalar.so -passes=ebpfos-share-scalar-calls,verify results/NEW-RUN/work/bound.bc -o results/NEW-RUN/work/scan.bc`.
   `llc-18 -mtriple=bpf -mcpu=v3 -filetype=obj results/NEW-RUN/work/scan.bc -o results/NEW-RUN/work/scan.o`.
5. `python3 experiments/proto/archive/performance/sched-machine-path/run.py --out results/NEW-RUN --form scan`.
   Run `paths.py --out results/NEW-RUN --form base` and then `--form scan`
   to decode every JIT, matching native image, callers and boundary bodies.
6. Build `context.cpp` with the same libbpf and two field-authority objects
   emitted in step 1. Package it plus base.o/scan.o/fields.tsv with RT's
   ordinary `component_run.guest`; invoke `/context __checkparam_dl`.
   This checks the real non-sleepable replacement load contract without
   calling any source body.
7. Build RT's controller with `RT_ENTRY_CAPACITY=135`, LLVM static Support,
   the same two field-authority objects and matching libbpf. The recorded
   `controller-build.log.gz` contains the exact link command. Invoke
   `entry_run.py --arm compiled` with that controller, scan.o, the unchanged
   372-row fields.tsv and 135-entry entry-sites.json, matching image,
   manager and observer ELF, and the existing scheduler-load executable.
   Omit `--observe`; the observer file is supplied but never loaded. Keep
   one quiescent group and rollback journal as RT does already.
8. `ledger.py` extracts the published instruction/entry checks. Its OUT
   constant names this historical run; set it to your new raw directory.
   It also reuses RT's committed correspondence for unchanged instructions.

Product integration is the general `ScalarComputations` pass and ordinary
cttz lowering, with tzcnt64 in existing default ABI discovery. The standalone
plugin permits applying that same logic to retained late IR without a
whole-image compiler batch. RT's separately landed constant-divisor and P's
wide-arithmetic changes were not replayed into this historical scan.o.

Host controls: `test_shared_scalar_calls.py --plugin .../scalar.so --out ...`,
`sharing-controls.cpp component-final.bc`, and
`test_cttz_instruction.py --plugin CTTZ_PLUGIN --out ...`.
Build the latter plugin from `whole_kernel/lower_cttz.cpp` with the same
LLVM flags. Host controls support semantic/binding exclusions, not a claim
of scheduler execution or latency. The existing broader `test_cttz.py`
retains its separate intrinsic regression coverage.
