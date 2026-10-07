# Private descriptor cloning — 2026-10-07

The retained C++ compiler admits a complete source descriptor-copy protocol
in a private compiled caller context. Source IR, saved raw BTF, config and
admission image are canonical Linux `2d3e88d9f` / LLVM18.1.3. Native Linux
runs separately as the oracle; no native implementation is bound into the
compiled program.

| Original source body | Compiled | Stock admitted | Running | New |
| --- | ---: | ---: | ---: | ---: |
| `bpf_dynptr_clone` | 1 | 1 | 1 | 1 |
| `bpf_dynptr_is_null` | 1 | 1 | 1 | 1 |
| `bpf_dynptr_is_rdonly` | 1 | 1 | 1 | 1 |
| `bpf_dynptr_init` | 1 | 1 | 1 | 0 |
| `bpf_dynptr_set_rdonly` | 1 | 1 | 1 | 0 |
| `bpf_dynptr_set_null` | 1 | 1 | 1 | 0 |

Every selected body is a complete singleton closure. All six original
prototypes and bodies remain as static source subprograms in one fixture
program. Closure auditing finds zero external source implementations.
The clone's original memcpy/memset survives unchanged. No new compiler rule,
kernel change, native registration, trust helper or bytecode rewrite is used.

The C++ write analysis records eleven field entries: constructor/setter/clear
footprints plus the clone's two full public `bpf_dynptr.__opaque` words on
each copy/NULL-clear path. Its report names nine integer-declared leaves, one
pointer clear and one pointer argument store. The opaque words can contain
a real pointer; the footprint is not a claim that their contents are scalar
or that ownership transfers. Actual pointer spill/reload state is checked by
the stock verifier in the linked caller. The compiler still refuses copies
through explicitly typed pointer leaves.

Fresh canonical four-vCPU KVM admission reports **573 analyzed instructions**
under the unchanged **1,000,000** limit, **seven JIT subprograms**, **1,114 JIT
bytes**. Actual loaded kernel BTF records all six source bodies and the driver.
Separate native/eBPF four-vCPU guests execute **1,024 paired cases, zero
differences**. The loader's `functions=2` denotes two fixture modes, not six
source bodies.

Both source and destination descriptors are constructed through the compiled
source export. There are 512 seeds per mode, covering NULL/non-NULL source,
offset/size values and both read-only flag states. Cloning a NULL source
returns `-EINVAL` and clears the previously constructed destination. A valid
copy preserves pointer identity, metadata and public query results. Clearing
the source alias leaves the copy's borrowed pointer usable for a payload read;
clearing the copy then leaves both descriptors NULL. Return values, metadata,
query states, guards and all payload words are compared; the native arm also
checks independent expected results.

These are ordinary private source-layout descriptors and a live, non-owning
payload, not verifier-owned BPF dynptr resources. There is no allocation/free,
reference consumption, escaping pointer, shared publication or destruction
proof. Public/private layout views preserve the source ABI and do not grant
authority for integer-derived pointers. General ownership, shared destinations
and arbitrary caller contexts remain unproven.
[Design and limits](../../docs/idioms/kernel-writes.md).

Differential execution uses the separately identified post-removal `e5604910b`
test bed with NET/test-run support. Canonical admission uses the pinned image;
the overwritten canonical ELF is not used. ELF/entrypoint checks, runtime
transaction reference-model host tests and **149** current M2 host tests pass.
Final artifact identities and admitted body membership match; retired Python
producers remain **0/82**. The preceding cleanup audit found no new core native
binding/substitution definition; twelve foreign dirty performance recipes
remain protected by the shared-checkout rule.

U's distinct source pilots move **17→20 compiled, admitted and running (+3
each)**; three controls are not counted again. None of the new bodies is in
the 1,012-function BusyBox trace. M2's latest independently published headline
is **29/21,462**, pending this evidence join. Complete subsystem/switching
admissions remain zero; all-eBPF boot is untested. No broad rollout is done.

Raw: `results/u-dynptr-range-closures-20261007.tar.gz`, with `final/` containing
the successful exact-object identities, write reports, admitted BTF members
and full serial/verifier logs. Initial extraction considered range adjustment:
that body writes a separate FILE pointee and needs its own ownership/view
design; it is not admitted or credited here. Only the six-body clone selection
is executed. Large IR and objects stay in `.build/u-dynptr-range-closures/`;
unused range/clone textual IR is removed, and the existing kernel is reused.

```sh
python3 experiments/u-imports/run-write-closures.py --pilot clone \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-dynptr-range-closures \
  --results results/u-dynptr-range-closures-20261007/repeat
```
