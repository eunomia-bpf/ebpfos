# Odd first visits saved stack while increasing verification work

The [odd-placement prototype](../../experiments/proto/bpf-loop-paired-odd-placement/README.md)
compares an odd first visit with an odd final visit around a two-visit
countdown loop at guarded bounds 31, 32 and 33. Both source forms preserve
visit order, volatile command reads and recurrence writes. Clang 18.1.3/
LLVM 18 BPF v3 output runs in one real KVM guest reporting Linux 7.1.8 #10,
built October 6, 2026. Stock verifier, JIT and budgets remain unchanged;
native variants execute separately in the same guest, untimed.

[Admission data](../../experiments/proto/bpf-loop-paired-odd-placement/admission.csv)
show all six forms admit. Odd first uses 657,781 processed instructions at
bound 31 and 805,239 at both 32/33; odd final uses 465,226 and 484,609.
First placement therefore adds 192,555 and 320,630 processed instructions,
and 4,345/7,540 total states, respectively. Peak states decrease by 12/50.
Maximum states per instruction rise by three at bound 31 and fall by one
at 32/33. These different statistics cannot stand in for one another.

First placement shrinks each entry from 1,336 to 1,296 ELF bytes, from 167
to 162 BPF slots and from 786 to 765 JIT bytes. Total loaded JIT text falls
from 4,330 to 4,309 bytes. Entry frames halve from 32 to 16 bytes, with two
static stack loads/stores rather than four each. Both still have 29 BPF/JIT
conditional branches and 24 direct call sites, with eight shared recurrence
bodies. Native entries shrink from 697 to 641 bytes. Executed recurrence
calls per input remain unchanged; no cycles were measured.

The [loop extract](../../experiments/proto/bpf-loop-paired-odd-placement/loop-code.csv)
shows a 64-bit group countdown and a 32-bit command ordinal in both forms.
Odd final keeps the loop ordinal even, using mask 254 and OR 1 for the
second command. Odd first begins the loop ordinal at zero or one, uses
255 masks and adds one for the second command. Its initial cursor update
remains useful, whereas the final placement's unused tail cursor update
loses its direction branch while retaining the volatile read. Guards,
masks, live values, spills and layout change together; the totals do not
identify a particular state-pruning cause. Successful logs provide only
final statistics, without detailed verifier states.

All 3,168 admitted BPF checks and 3,168 native checks match the independent
oracle, including empty and one-visit paths. Only valid guarded counts
execute; final snapshots do not prove every intermediate write or Linux
behavior. Smaller code and fewer spills increased verification work here,
while peak states decreased. This supplies no generic lowering, runtime
speedup, admission cutoff or WK gain.

Raw: `results/proto-bpf-loop-paired-odd-placement-20261010/`, containing
compressed sources, compiler output, KVM serial/guest archive, full stock
logs, public code dumps and generated-work archive. The cited README
analyzes this run and adjacent CSVs retain its small key data. Compressed
raw remains; archived uncompressed work retires only after publication.
No whole-image batch, canonical input copy or product/kernel change.
