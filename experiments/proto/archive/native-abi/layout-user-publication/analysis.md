# Migrated fields, partially published accessors

The [preceding layout control](../../process-versions/shared-state-layout/README.md) bound one
reordered helper to unmigrated shared storage. This control first executes
the field migration, then measures separate reader/writer publication.
The [two-helper failure control](../../runtime/two-helper-publication/README.md) already
measured attachment failure with unchanged layouts. All attachments here
succeed; the question is which layout each accessor interprets.

Raw: `results/proto-layout-user-publication-20261011-01/`. Separate native
and compiled four-CPU, 1-GiB KVM boots use QEMU 8.2.2, `-enable-kvm -cpu host`,
and Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0 / GNU ld 2.42.
The existing image is read in place; SHA-256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Clang 18.1.3 builds native C and BPF C at O2; BPF uses
`-g -target bpf -mcpu=v3`. The static C++ controller uses libbpf's C API,
`-Wall -Wextra -Werror`, and retained library
`/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a`.
The image contains older project services. This control uses ordinary stock
TC scalar maps and `freplace`. No permission filter, typed-store extension,
verifier budget or JIT semantics are changed.

Original and reordered BTF records are both named `shared_state`, size 32.
Counter/marker offsets change from 0/8 to 8/0; unsigned 64-bit sum and call
count remain at 16/24. A fixed 80-byte report map records actual writer and
reader returns, writer before/after values, reader counter, generations,
call counts and migrations. Both exports have prototype `u64 (u64)`.
The writer increments counter, adds its new value to sum and returns it.
The reader returns counter plus its scalar bias, which is increment + 11.

The manager preloads both candidates and shares both maps through libbpf.
Recorded map IDs confirm one state map for all accessors. Migration is a
separate operation of the admitted TC entry: two scalar loads and stores
swap counter/marker wire words. All migrated snapshots preserve the four
logical field values before publication. The map descriptor retains original
BTF; the fixture supplies the changed interpretation. These ordinary scalar
accesses do not exercise product field authority or typed pointer stores.
The migration is hand-specified C, not a migration-generator implementation.

Each original call returns before migration. The controller publishes only
the writer, only the reader, or both before the middle call. Partial policies
then attach the missing accessor before the following call. Source calls are
withheld during every manager operation; this is a deliberate test schedule,
not a concurrent entry protocol. All calls execute on CPU 2. The compiled
guest invokes actual JIT code through TC `BPF_PROG_TEST_RUN`, repeat one.
Native C uses the same writer, reader and migration bodies, with `memcpy`
into/out of typed local records to avoid incompatible C aliases, and separate
function bindings in its own guest. Compiled mode never calls the native
comparison functions. Neither guest installs a test module or kfunc.

| Trial 0: initial counter 100, marker 1000; adds 1, 3, 5 | Middle writer return | Middle reader return, bias 14 | Final counter | Final sum |
|---|---|---|---|---|
| No replacement | 104 | 118 | 109 | 314 |
| Migrate, publish writer only | 104 | 1014 | 109 | 314 |
| Migrate, publish reader only | 1003 | 115 | 106 | 1210 |
| Migrate, publish both before calling | 104 | 118 | 109 | 314 |

Each policy has 16 trials with initial counter `100 + 13*trial`, marker
`1000 + 17*trial`, and first increments 1, 3, 7 or 19. Later increments are
two and four larger. Every writer-only trial returns the marker through its
old-layout reader, despite preserving the counter and sum. Every reader-only
trial writes the marker through its old-layout writer; completing publication
leaves the final counter short by the middle increment and retains the changed
marker and sum. Every both-accessor trial matches the actual unchanged-history
counter, marker, sum and helper returns. Native and JIT agree on the partial
protocol's consequences; these are not compiler mismatches or memory-bound
violations. All 128 cases and 896 stage rows match across the two boots.
Each guest executes 192 source calls / 384 helper calls and 48 migrations.
All 96 compiled links attach and close. Unexpected controller/result errors
and recursion misses are zero; neither kernel log contains a warning, BUG,
Oops or lockup.

All 97 loads admit at the unchanged 1,000,000 work limit. The base has 147
loaded BPF instructions / 679 JIT bytes / three functions; verification
processes 99 instructions with eight total/peak states. Each of 48 writers
has 47 / 219 / one, with 33 processed instructions and two states; each of
48 readers has 39 / 188 / one, with 25 processed instructions and two states.
Every candidate executes. The first build and both boots pass;
`attempts.csv` contains two completed guest rows and no failed attempt.

The existing [layout lesson](../../../../../archive/lessons/shared-state-layout-versus-call-prototype.md)
now includes migrated-state partial publication. Design already requires
joint publication of every function using a changed type. This finite control
adds no product check, accessor enumeration or migration generator. Escaped
aliases, active calls, pointer/lock-bearing layouts and arbitrary concurrent
migration remain open. Compressed source, command, object, IR, BTF, native/JIT
disassembly, verifier and guest evidence remains in raw. Disposable build/guest
trees are removed only after the report and CSVs are pushed; canonical assets
are never copied.
