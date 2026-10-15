# Analysis

Raw `results/proto-btf-catalog-size-20261015-01/` retains the first complete
construction and all four real KVM boots. `context.json.gz`, per-guest command
receipts and `version.gz` describe the reused #63 historical diagnostic image;
its hash is `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
No image, canonical IR or BTF was copied. `sites.json.gz` reuses the earlier
canonical source inspection. Frozen sources, unchanged SC guard, generated
export-name metadata, build logs, disassembly and module sections remain
compressed. Temporary build/guest files were removed after collection.

Each guest uses identical module, BPF caller and controller bytes. The native
arm bypasses dispatch for the same actual ramfs callbacks. The indexed arms
vary only the initial active count, 3/64/512, reserving the same arrays.
`report.py` checks the frozen sources, successful guest/controller outcomes,
96 positive calls per arm, source results and positions, live cursor presence,
and 288 -EPROTOTYPE controls per compiled arm. It also checks the active
catalog, shared BTF descriptions and preserved file-reference verifier log.
The extraction passed directly: 288 compiled/native matches, 864 expected
refusals, zero errors. There was no failed guest, rebuild or execution retry.

Read/seek/fsync medians at 512 entries are 1,040/760/820 ns, versus 1,230/860/950 ns
at 3 and 1,030/750/820 ns at 64. The sequential single-boot samples cannot attribute
the lower medians to catalog growth. The read maximum 245,270 ns and native seek
maximum 51,970 ns remain visible in `measurements.csv` and `cases.csv`; no isolated
scheduling cause is established. Only three searched targets are timed, not
a uniform distribution over the 512 entries or a worst-case search workload.

Construction grows from 27.455 ms at 3 to 730.166 ms at 64 and 4,546.273 ms at 512.
The last arm scans 768 additional exported names and skips 259, accepting 509
in addition to the three required targets. Used record bytes grow 48→1,024→8,192;
all controls reserve 8,192 index bytes plus 4,096 callable-address bytes and an
active-count word. Candidate names and other module memory are additional.
The construction timer includes lookup, original full checks and sorting;
there is no phase timing to attribute those costs separately. Metadata
printing occurs after the timer. Native preparation 21.978 ms is separate
from its callback times.

Every actual candidate still passes exact permanent-core function start,
consistent symbol and unambiguous same-image BTF resolution plus the original
full self-type comparison. Runtime keeps two exact-address searches and the
same full type comparison. Native built-in exported GCC C-ABI candidates are
specific to this setup; this is not P's general physical-ABI catalog producer.
Extra entries are never executed here. The read fixture remains NULL/count zero;
full VFS bodies, arbitrary user buffers, full internal side effects and BPF
callee admission remain untested. Caller admission remains 86 processed under
the unchanged 1,000,000 limit. No verifier, product or kernel-image modification,
whole-image run, WK admission gain or kernel replacement is claimed.

The concrete SC handoff is the active-count search over fixed immutable
16-byte records, with the original construction and runtime checks retained.
Lookup remains small in this 512-record case; the repeated construction scan
is now the measured cost. Dynamic publication/type/lifetime changes and
large-image scaling remain separate questions. U's existing three-loop
may_goto result is unchanged and receives no new execution credit.
