# Private borrowed descriptor lifecycle — 2026-10-07

The C++ source-write analysis accepts a direct pointer argument stored into
one complete BTF pointer field with the same stripped pointee type. It records
the argument index and keeps the original store. This declaration grants no
pointer trust, ownership, lifetime or publication permission: the stock
verifier checks the actual linked caller and pointer spill/reload.

| Original source body | Compiled | Stock admitted | Running | New |
| --- | ---: | ---: | ---: | ---: |
| `bpf_dynptr_init` | 1 | 1 | 1 | 1 |
| `bpf_dynptr_set_rdonly` | 1 | 1 | 1 | 1 |
| `__bpf_dynptr_is_rdonly` | 1 | 1 | 1 | 1 |
| `bpf_dynptr_set_null` | 1 | 1 | 1 | 0 |

Each is a complete singleton source closure from the configured image. One
compiled fixture links all four unchanged bodies as static subprograms with
their original prototypes. There are zero external source implementations.
The constructor stores its actual pointer argument, offset and encoded size;
the source setter/getter implement the read-only flag; the null setter clears
the complete descriptor. Seven write records describe five scalar leaves,
one NULL pointer clear and one pointer argument store. The C++ BTF header
emitter supplies the exact descriptor and enum declaration; fixture assertions
check the original ABI. No kernel, verifier, bytecode or native registry is
changed.

The previous C++ rule rejects this same four-body source extraction with
`non-scalar write needs a separate contract` (`old-rule-selected.log`). With
the rule, the exact final object passes fresh canonical four-vCPU KVM stock
admission: **332 analyzed instructions**, unchanged **1,000,000** limit,
**five JIT subprograms**, **759 JIT bytes**. The loader records all four source
bodies plus the driver from the actual admitted kernel BTF.

Separate native and eBPF four-vCPU guests execute **1,024 paired cases, zero
differences**. Two modes each cover 512 seeds: the compiled constructor receives
NULL or a real pointer into a private live four-word payload; one mode sets
the read-only flag, both read it and clear the descriptor. The driver reads
through the actual pointer retained in the descriptor, checks guards and all
payload words, and checks the cleared descriptor. The native arm also checks
independent expected size/type/flag/offset results. The loader's
`WRITE_EXECUTED functions=2` counts fixture modes, not source bodies.

This is private non-owning borrowing into a private stack descriptor. Its
metadata flag does not alter verifier access permissions. The memory is an
ordinary source-layout object, not a verifier-owned BPF dynptr resource.
Neither storing nor clearing its pointer consumes an owned reference. Shared
publication, ownership transfer, allocation/destruction, synchronization and
arbitrary caller contexts remain unproven.
[Design and limits](../../docs/idioms/kernel-writes.md#private-pointer-argument-retention).

Source IR, saved raw BTF, config and admission image are canonical Linux
`2d3e88d9f` / LLVM18.1.3. Execution uses the separately identified post-removal
`e5604910b` test bed with NET/test-run support. The overwritten canonical ELF
is not used. All **62** host write-contract controls pass, including
incompatible pointees, offset/integer-derived pointers and byte/local pointer
publication refusals. Accepted source stores remain unchanged. ELF/entrypoint
checks, the runtime transaction reference-model host tests and **145** current
M2 host tests pass. Retired Python producers remain **0/82**, and the three
retired native-cut selectors remain absent.

U's distinct source pilots move **14→17 compiled, admitted and running (+3
each)**; the null setter is a repeated control. None of the three new bodies
is in the 1,012-function BusyBox trace. M2's latest independently published
headline is **26/21,462**; these three await its evidence join. Complete
subsystem/switching admissions remain zero; all-eBPF boot is untested. This
step proves a scoped idiom pilot and performs no broad rollout.

Raw: `results/u-borrow-writes-closures-20261007.tar.gz`, with `final-artifact/`
holding the final successful identities, reports, admitted BTF membership and
serial/verifier logs. `final/` retains the initial successful run. Preliminary
candidate extraction considered `bpf_dynptr_data` but discarded its raw
register ABI before implementing the pilot; it is not credited. The old-rule
refusal and host checks remain in the archive. Large IR, tools and objects
stay in `.build/u-borrow-writes-closures/`, using the existing kernel image.

```sh
python3 experiments/u-imports/run-write-closures.py --pilot borrows \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-borrow-writes-closures \
  --results results/u-borrow-writes-closures-20261007/repeat
```
