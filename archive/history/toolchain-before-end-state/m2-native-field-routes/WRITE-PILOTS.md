# Scalar field-write pilots, 2026-10-06

The [write design](../../docs/idioms/kernel-writes.md) passes its two
complete source-body pilots. Both canonical functions previously stopped at
stores and have only `kernel_field_write` in the census. Their original
Linux bodies are compiled, stock verified and run on their original kernel
arguments. No rollout or whole-cohort gain is claimed.

| Function | Stock admitted | Running | Compiled calls | Fallbacks | Declared fields |
| --- | ---: | ---: | ---: | ---: | --- |
| `bprm_stack_limits` | 1 | 1 | 4 | 0 | `linux_binprm.argmin`, offset 16, width 8 |
| `vm_stat_account` | 1 | 1 | 42 | 0 | `mm_struct.total_vm` 296, `exec_vm` 328, `stack_vm` 336, `data_vm` 320; width 8 |

**2 emitted /2 stock admitted /2 bound /2 running; 46 compiled calls,
zero fallback, identical BusyBox output, first divergence −1.** All twelve
guests complete with QEMU exit zero, `F_GUEST_END` and empty console recovery;
four vCPUs /3 GiB. The final paired tests load the same two objects in each
arm. The ordinary source branches and five 8-byte stores remain in BPF;
the verified programs include both complete source bodies, not probes.

## Permission and pointer-fact controls

| Entry choice | Field declarations | Admissions |
| --- | --- | ---: |
| Original policy: global binprm subprogram, native-context MM | None | 0/2 |
| Original policy | Exact fields | 1/2 (MM only) |
| Borrowed native context for both | None | 0/2 |
| Borrowed native context for both | Wrong width 4 | 0/2 |
| Borrowed native context for both | Exact width 8 | 2/2 |

The grant alone cannot bypass `untrusted_ptr_linux_binprm` in an independently
checked global BPF subprogram. The frozen pilot uses U's opt-in
`EBPFOS_ROUTE_BORROWED_ENTRY` policy to reuse the existing checked native-context
entry with private source callees. It preserves the actual entry argument;
it introduces no trusted cast, runtime bounds test or new verifier analysis.
The MM entry already selected that mode because its native struct name is
not unique. No native kernel source, verifier budget or bytecode is changed.

The load-time declarations use the existing pinned L1 program-type callback;
the stock verifier still validates BTF member, offset, width and scalar kind.
Kernel callbacks reject readonly/untrusted/nullable registers. No declarations
and width 4 both return `EACCES` at the source's first store. The untrusted
global-subprogram control also returns `EACCES` despite its exact grant.

`field_grants.cpp` resolves an **explicit reviewed pilot permission input**
through libbpf's C BTF API; it does not infer ownership or promote writer
candidates to owned fields. The five rows in `write-permissions.tsv` authorize
these functions' existing scalar updates. Both loaders pass that same immutable
input before `BPF_PROG_LOAD`; libbpf borrows its storage until load returns.
They neither modify the object nor copy/write back kernel objects.

The canonical libbpf archive predates the field setter symbol. This experiment
builds libbpf from the same pinned kernel source; the image already implements
the interface. Loads without declarations also work with the old archive;
requested declarations return `EOPNOTSUPP` if that API is absent. The final
paired guests rerun after this compatibility change with unchanged verdicts
and counters. A separate old-lib guest reaches the same two no-grant store
rejections. New kernel services, arch headers and verifier changes: **zero**.
There are no source-body native imports; result capture is the existing L1
entry substrate. Call share over all native workload calls is unmeasured.

## Identities, reproduction and limits

Current canonical source: 1,012 functions, Linux **7.1.8**, kernel
`2d3e88d9fb7725029ffa85e56a6374b204d77a57`, LLVM **18.1.3**;
`/workspaces/canonical/20261006-2d3e88d9f/`. Compiler base:
`3206638dcbc0d9df33a1fd5560e020b30b8b494e`.
At measurement U's one-line opt-in policy was a shared uncommitted edit;
this workstream freezes its exact C++ source and diff in the raw archive and does
not stage U's file. The native image stays at the canonical source pin with
ordinary C++ native-entry instrumentation and generic cohort bindings.

Image SHA-256:
`01bad2b997fcc78a6c08860c4a94f36cccbed9c3e3f5fcfbc9fceecb417319ac`.
Borrowed-entry C++ source SHA-256:
`0a530b7babe2db914f36c0c7a7637c152e00fd748f53d1abc9da9adf5385e09f`.

The raw archive retains both entry variants, original source cuts, BPF objects
and disassemblies, all guests, actual image/ELF/BTF/map/config, libbpf, frozen
C++ tools, recipes, permission input and commands. Whole-kernel IR stays on
the PVC. The initial generic native-round report projects the two-function
pilot onto the full canonical table and labels missing roots at load; that
is not a full measurement. The paired two-function result is authoritative
for this experiment. The last complete cohort result remains **23 running**.

Reproduce the paired oracle with already emitted source bodies and the same
instrumented image using [run-write-pilots.py](run-write-pilots.py):

```sh
python3 experiments/m2-busybox-set/run-write-pilots.py \
  --build BUILD.tsv --entries ENTRY_REPORT_DIRECTORY \
  --image MATCHING_IMAGE --btf MATCHING_VMLINUX --libbpf PINNED_LIBBPF.a \
  --field-tool FIELD_GRANTS_CPP_TOOL --work SCRATCH --out RESULTS
```

The supplied recipe freezes the compiler; `runtime/run_native_round.py`
performs source extraction, native bindings and BPF codegen. The field tool
is built with C++17 and libbpf; Python only orchestrates or generates the
deliberately wrong-width test data. No removed Python generators are restored
or called (0/82 present in the recorded audit).

This is a bounded normal BusyBox execution, not exhaustive testing of MM
flags, failed exec, all write branches or concurrency. Caller synchronization
and lifetime stay native. Global/per-CPU global writes, pointer/bitfield/atomic
stores and writes through loaded child pointers remain unproven. Arena
compat provides isolation, not verification; it is not used by these pilots.

Raw evidence: `results/m2-write-pilots-20261006.tar.gz`.
[Structured outcomes](write-pilots-2d3e88d-20261006.tsv).

Archive readback: **666 files /231,797,073 uncompressed bytes /46,121,450 compressed bytes**; every payload compared before expanded results were retired. Archive SHA-256: `93a6f3c77b0c04347b9568d1fb54ad8107ec2065425533b6f121ed6d456eb10e`. One instrumented build variant remains; completed canonical scratch is retired.
