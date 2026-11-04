# Scalar call compatibility leaves a state-layout obligation

The preceding [exported-reference control](../../runtime/exported-object-write/README.md)
kept one object layout throughout publication. This experiment measures the
next layout obligation: a scalar export can access state whose layout is not
represented by its callable arguments. The earlier
[BTF migration control](../../../../../archive/experiments/proto/archive/native-abi/btf-layout-migration/README.md) measured native
field copying and quiescence; it did not measure stock helper attachment to
a map shared by differently compiled accessors.

Raw: `results/proto-shared-state-layout-20261011-01/`. Separate native and
compiled four-CPU, 1-GiB KVM boots use QEMU 8.2.2, `-enable-kvm -cpu host`, and
Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0 / GNU ld 2.42.
The existing image is read in place; SHA-256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Clang 18.1.3 builds both native C and BPF C fixtures at O2; BPF uses
`-g -target bpf -mcpu=v3`. The static C++ controller uses libbpf's C API,
`-Wall -Wextra -Werror`, and the retained
`/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a`.
This image contains older project services. Ordinary stock TC map and
`freplace` checks are used here; no project permission filter, typed-store
extension, verifier budget or JIT semantics are changed.

Actual object BTF shows two 32-byte records named `shared_state`: original
counter/marker offsets 0/8, reordered offsets 8/0. Sum and call count remain
at 16/24. All fields are unsigned 64-bit scalars. A fixed 40-byte report map
records before/after counts, the actual helper return, calls and generation.
The helper's unchanged BTF prototype is `u64 (u64)`. The original TC entry
records the return of its direct helper call. A replacement looks up its own
state-map binding, performs the same C field operations and returns. No
pointer enters through the scalar helper signature.

The controller reuses the report map for every candidate. For shared-state
policies it also calls `bpf_map__reuse_fd` for the state map. The API succeeds,
the program admits and the helper attaches. Recorded map IDs confirm that
the original and candidate use one map in both shared policies and distinct
maps in the separate policy. Candidate BTF is recorded before map reuse;
all 196 member records retain the actual compiled layout. These are ordinary
scalar map accesses, not owning-pointer stores or a product authority test.

Sixteen trials per policy use initial counter `100 + 13*trial`, marker
`1000 + 17*trial`, and increments 1, 3, 7 or 19 followed by increments two
and four larger. The first original call finishes before publication. The
candidate call finishes before detachment. The following call executes the
restored original helper. The separate-map control explicitly swaps the two
wire words when transferring the four scalar fields before attachment and
back after detachment. Transfer occurs with no invocation active. This is a
hand-specified fixture transfer, not BTF-generated or verified migration.

Native C compiles the same `step.h` for each layout and helper generation.
It uses `memcpy` into/out of its own typed local record, avoiding aliases
between two C record types. Native functions execute in user space inside
their separate Linux guest. The compiled mode executes only actual TC JIT
code through `BPF_PROG_TEST_RUN`, repeat one; it never calls the native
comparison functions. Neither guest installs a test module or kfunc.

| Trial 0: initial counter 100, marker 1000; adds 1, 3, 5 | Candidate return | Original-layout marker after candidate | Final counter | Final sum |
|---|---|---|---|---|
| No replacement | 104 | 1000 | 109 | 314 |
| Compatible shared map | 104 | 1000 | 109 | 314 |
| Reordered shared map | 1003 | 1003 | 106 | 1210 |
| Reordered separate map, explicit transfer both ways | 104 | 1000 | 109 | 314 |

All 16 reordered shared-map candidates per guest increment the original
marker rather than its counter. Each final counter is short of the actual
no-replacement result by precisely the candidate increment; each candidate
return and accumulated sum also differ. Every other policy preserves both
fields, returns and sum. This is native/compiled agreement on the deliberately
incompatible state binding, not a compiler mismatch or a verifier memory
safety failure. All 128 case rows and 768 stage rows match across the boots.
Each guest completes 192 calls; all 48 compiled links attach and close.
Unexpected result/controller errors and recursion misses are zero. Neither
kernel log contains a warning, BUG, Oops or lockup.

All 49 loads admit at the unchanged 1,000,000 work limit. The base has 67
loaded BPF instructions, 323 JIT bytes and two functions; verification
processes 46 instructions with three total/peak states. Every candidate has
47 / 219 / one, with 33 processed instructions and two total/peak states.
Every candidate is executed. The first build and both boots succeed;
`attempts.csv` has two completed rows and no failed attempt.

The [lesson](../../../../../archive/lessons/shared-state-layout-versus-call-prototype.md)
records the observed distinction. Design already requires layout versions and
joint publication of every type user. This experiment supplies no product
check or migration implementation. General concurrent transfer, escaped
aliases, layout changes with locks/pointers, semantic defaults and abstract
state preservation remain open. Compressed sources, commands, objects, LLVM
IR, BTF, native/JIT disassembly, verifier logs and guest outputs remain in raw.
Disposable build/guest trees are removed only after the report and CSVs are
pushed. Canonical IR, BTF and images are never copied.
