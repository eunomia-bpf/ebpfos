# Measured recovery boundaries

The preceding [progress window](../migration-progress-window/README.md)
showed why reservation is needed before an overlapping prefix changes fields.
Its owner always finished. This prototype asks whether that same reserved
phase establishes that an undo value exists after an ordinary error return.
The earlier [native population rollback](../../../../../archive/experiments/proto/archive/runtime/migration-rollback/README.md)
compared shadow storage with partial in-place writes, rather than the validity
of an individual reserved migration's journal.

`results/proto-migration-undo-validity-20261011-01/` is the only attempt.
Both builds and both KVM runs completed. `native/` and `compiled/` retain
cases, two-actor stage reports, verdicts, controller status, kernel logs and
CPU/kernel identities. The compressed serial outputs, guest archives, build
commands, executed source snapshots, native/object/JIT disassembly and actual
loaded instructions remain alongside them. [Attempts](attempts.csv) accounts
for both guests. No guest warning, BUG or Oops was observed; the compiled
kernel log includes the informational greatest-stack-depth line for kwatchdog.

The reused image is `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`,
Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63 SMP PREEMPT_DYNAMIC, built with
GCC 13.3.0 and GNU ld 2.42 on October 3. Both launch records name image SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
This existing test image includes project services; these ordinary TC programs
use the stock map, atomic and verifier/JIT paths. No verifier change or budget
change was made. Clang 18.1.3 compiled both bodies at `-O2`; BPF used
`-target bpf -mcpu=v3 -g`. The controller is static C++ using libbpf's C API.
QEMU 8.2.2 ran with `-enable-kvm -cpu host -smp 4 -m 1024`.

The state ARRAY holds one 40-byte record: counter word0, marker word1, running
sum, call count and version tag. The journal ARRAY holds one 24-byte record:
saved counter, saved-valid flag and phase. Two 184-byte report slots record
each actor's operations and returns. [Map metadata](maps.csv) and
[all 31 BTF fields](layouts.csv) reflect the actual objects and 112 loads.
Native mode uses separate local records and the same C field bodies; it does
not call BPF programs. These are deliberately small compiler/runtime protocol
fixtures, not Linux allocation bodies or a compiled kernel migration runtime.

After an original write, CLAIM atomically changes original=0 to busy=1.
PREFIX atomically reserves phase 0 to copying=3. Each selected source branch
returns error number 5: before saving; after storing the original counter and
setting saved-valid=1; or after also overwriting word0 with word1. Thus every
failed migration has the same busy tag and copying phase. These are deliberate
source error returns, not memory faults or externally killed invocations.
The native call or BPF test-run syscall has returned before any recovery runs.

The CPU-1 busy read returns zero and increments its deferred count; it accesses
no layout field. CPU 2 then invokes compiled ABORT. Blind undo always stores
the journal counter into word0. Checked undo skips that store if saved-valid
is zero. Both clear the saved-valid flag and phase and atomically reopen the
original version. Later reads and the following write use the original
layout. No host map writeback performs recovery. Readers run in joined
threads; no invocation overlaps recovery, so ordinary native field accesses
introduce no C data race. The journal's retained value alone does not imply
validity. All trials begin with a fresh journal whose value and flag are zero.

| Failure point | Blind undo, 16 trials/guest | Checked undo, 16 trials/guest |
|---|---|---|
| Before counter save | Restores zero into an untouched counter; wrong reads/writes | Skips undo; preserves old state |
| After save and valid flag | Restores saved counter; preserves old state | Restores saved counter; preserves old state |
| After source overwrite | Restores saved counter; preserves old state | Restores saved counter; preserves old state |

Trial 0 starts at counter 100, marker 1000. The original increment of 1
returns 101. Failure before saving leaves word0=101, journal counter=0,
saved-valid=0 and phase=3. Blind abort sets word0=0. The read with bias 14
returns 14; the following increment of 3 returns 3; final counter=3,
marker=1000, sum=104 and calls=2. The checked control and unchanged history
return 115 and 104, then finish at counter=104 and sum=205. At the after-save
boundary the journal instead contains valid counter 101; at the after-store
boundary word0=1000. Both recoveries restore 101 in those trials.

`extract.py` independently derives all 224 trial results, every field of
4,032 actor reports and all 2,016 shared snapshots from the chosen inputs and
source boundaries. It compares both guests exactly and compares each policy
with the actual unchanged-history cohort. [Cases](cases.csv) and
[states](stages.csv) preserve the key observations; the compressed raw keeps
both actor reports. [Summary](summary.csv) counts 16 wrong pre-save undos per
guest, 48 correct checked controls and 32 correct blind post-save controls.
Each guest executed 848 entries, 224 writes, 336 reads, 96 claims, 96 prefixes
returning error, 96 aborts, 80 applied undos and 16 skipped undos. Both report
zero unexpected errors and zero recursion misses.

Every [admission](admission.csv) reports 169 loaded BPF instructions and
851 JIT bytes in one function. The actual JIT/translated byte counts and
function lengths agree with kernel queries. Stock verification processed
187 instructions with 14 total and peak states; work limit stayed 1,000,000.
The error behavior is preserved equally by native code and the admitted JIT.
Admission alone cannot establish a migration's recovery semantics.

The measured fix adds one eight-byte validity field to the source journal;
it protects an observed undo-before-save bug. It is a fixture control, not a
new compiler rule. Failure between saving and setting validity, torn writes,
recovery while an owner remains active, repeated recovery, multiple objects,
allocation failure, code publication, type-version linking and automatic
Linux lowering remain open. No runtime performance or general recovery proof
is inferred from these ordered source boundaries.
