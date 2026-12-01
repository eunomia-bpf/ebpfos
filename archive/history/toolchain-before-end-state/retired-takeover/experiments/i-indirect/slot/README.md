# Compiler-native direct-slot experiment

This is a focused KVM differential, not the full unified cohort. It selects
the canonical BusyBox-executed `__accumulate_pelt_segments` and builds its
native bridge during ordinary Clang Kbuild compilation with the C++ entry
and slot plugins. The unchanged Linux body remains the native oracle and
counted fallback. The BPF object is the same object produced by the scalar
slot cohort pipeline; it is not regenerated into a diagnostic shape.

The fixed C fixture only binds the compiler-produced stable slot, reads
counters and invokes the compiler-produced tuple probe/oracle. It has no
per-signature stub or Linux implementation. The loader leases the maps in
the kernel's actual program map-ID list; libbpf can create unused maps for
constant data retained only in debug metadata, and those are not program
resources. Admission's ownership and exact-map checks remain intact.

`run-kvm.sh OWNED_SOURCE REUSED_KERNEL_OUTPUT PROVIDER_OBJECT NATIVE_JSON RESULT`
builds the fixture, relinks the already instrumented kernel, loads and seals
the stock-verified provider, publishes it under the compiler's BTF-derived
role, and tests three states: unbound native calls, bound compiled calls,
and a drained slot taking native fallback. All 12,000 results are compared
with the original Linux body. During the BusyBox window no tuple probe is
called; compiled counts come from ordinary compiler-instrumented kernel
call sites. BusyBox's output is compared after clearing the binding.

Prerequisites for the instrumented native build:

```sh
export EBPFOS_ROUTE_EMIT=1 EBPFOS_ROUTE_SLOT_NATIVE=1 EBPFOS_ROUTE_SLOT_ORACLE=1
export EBPFOS_ROUTE_COHORT=/absolute/path/one-function-names.txt
export EBPFOS_ROUTE_BTF=/path/to/matching/vmlinux
export EBPFOS_ROUTE_NATIVE_ABI=/path/to/compiler-native-abi.bc
make -C OWNED_SOURCE O=REUSED_OUTPUT LLVM=1 \
  KCFLAGS='-fpass-plugin=/absolute/path/route_entry.so -fpass-plugin=/absolute/path/route_slot.so' bzImage
```

The experiment's current helper uses the workstream's matching BTF/dictionary and
one reused kernel variant. The program/native JSON is compiler output from
`ebpfos-route-entry,ebpfos-route-slot-native`; Python in the shell helper only
reads those data to configure the fixed fixture and Kbuild flags. It does not
read source/IR or emit signature-dependent code.

Completed evidence: `results/i-entry-bridge-20261005/slot-kvm/console.log`:
**1 compiled / 1 admitted / 1 composed / 1 exercised**, 12,000 comparisons,
zero mismatches, 44 ordinary compiled calls and zero native fallbacks in the
BusyBox window. Closed-gate native fallback passes. Linux 7.1.8, Clang/LLVM
18.1.3, four real KVM vCPUs, image SHA
`06fdb42e36949068727ffacd05427982b879a6450234d8770c07148db9c95713`.
The verifier processes 3,289 instructions at its stock 1,000,000 limit.
Its source is byte-identical to S's snapshot, and the Linux PELT source is
byte-identical to the pinned kernel source. Config, compiler/program/source
identities, disassembly, image and raw failures are retained with the run.

Movement: this compiler-native direct path goes **0 → 1 running function**.
This does not add one to the retired redirection path's prior count (which
already included PELT), and it does not establish a full-cohort running count.
