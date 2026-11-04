# Short-circuit ID lookup, 2026-10-13

Completed WK `140427Z` records `serio_match_port` compiled but rejected for an
infinite loop, blocking four overlapping BusyBox paths. Existing READMEs were
checked before selection. The higher leading/next-layer loops already have
measured answers; this is another BusyBox-path table lookup. It compares
metadata only and performs no device operation or low-level assembly.

One original function is extracted from canonical LLVM 18.1.3 IR using WK's
existing `184705Z` linker, with command/result and selected graph retained
compressed in `results/proto-serio-match-20261013-preflight/`. The first layout
report assumes a literal `struct.serio_device_id` LLVM name and aborts before
BPF emission; the source uses merged `struct.anon.50` with four byte fields.
The corrected report follows actual source GEPs. Source port bytes reside at
201–204, while table records have stride four and order type/extra/id/proto.
This supplies private fixture coordinates, never BTF authority or permissions.

Separate four-vCPU/1-GiB native/BPF KVM guests boot the existing Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0/binutils 2.42, image SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
BPF uses LLVM 18.1.3/BPF v3, unchanged stock verifier/JIT semantics and the
1,000,000 processed-instruction limit. This differs from WK's L1 image and
is no unmodified-upstream-image claim. Actual QEMU 8.2.2 commands, serial logs,
compiler versions, original/transformed objects and full verifier logs remain
compressed under `results/proto-serio-match-20261013-03/`.

The independently checked unsplit diagnostic stops at instruction 70 after
208 processed instructions. One-step/group forms independently admit at
310/361 processed instructions with 24/31 states. Objects have 194/257 BPF
instruction slots and 1,048/1,333 reported entry JIT bytes. The 205,856-byte
map contains private inputs and traces; the unchanged 160-byte state record
has fourteen source cells. These are static costs, not a timing result.

All 2,240 original and observed native calls agree with an independent table
model. Both BPF forms match 4,480 comparisons and 687,072 ordered reads, all
source bytes and pending read prefixes. Every pending result stays sentinel;
done/invalid phases are byte-preserving. Histories include all wildcard masks,
empty through 257-row tables, first/middle/last/absent outcomes, 0/1/254/255
byte cases and sentinels whose ignored fields and successor look like matches.
`extract.py` independently consumes each trace in the source's comparison
order, including 13,880 repeated proto reads. It recovers 17,680/17,280/17,040/
16,720 mismatches at type/proto/extra/id, totaling exactly 68,720 single-step
back edges. Grouped calls return pending 3,920 times, maximum sixteen per call.
No table-length cap is introduced; final output follows source completion.

Attempt `-01/` emits BPF objects, then stops on a copied runner's unsupported
separate `traced` mode before KVM; this shape emits native original and clone
together. Correcting that runner reaches `-02/`'s C++ build, which rejects an
obsolete unused helper under Werror. Removing the helper permits completed
`-03/`. A subsequent host extraction assertion expects inlining labels from
the preceding prototype; it is corrected to the actual recorded source edge
and reads the same retained outputs, without another guest. First failures
and source snapshots remain compressed; `attempts.csv` distinguishes them.

The README records the exact latch, already-advanced cursor, fixed port-field
addresses and next header for U. All executed C/C++ sources match final files.
The private checked reader does not establish live source pointer contracts,
concurrent metadata changes, lifetime or same-context compiled re-entry.
Original WK admission gain is zero. No product, kernel, native-set, KOperation
or encoding change is made. Raw outputs are compressed; no canonical input
is copied, no whole-image batch starts, and every CSV stays below 1 MB.
