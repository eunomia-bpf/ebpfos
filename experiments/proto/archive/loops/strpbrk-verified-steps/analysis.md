# Nested scans with a first-match pointer result

Raw: `results/proto-strpbrk-verified-steps-20261012-01/` through `-03/`.
Frozen sources, shared generic cut, selected IR, emitted objects, native
disassembly, complete byte streams, commands, stack reports, verifier and
guest logs remain compressed. Attempt one runs no guest. Attempts two and
three each run a native KVM guest and a separate BPF KVM guest. Final native
and compiled controllers return zero. Expanded scratch is archived and
stream-byte checked before removal, after analysis and CSVs are pushed.

The [recorded priority list](../../../../../archive/experiments/proto/archive/loops/integer-parser-verified-steps/priority.csv)
ranks `strpbrk` twentieth: WK `20261011T175901Z`, ID 20731, loop-bound
cluster, 12,263 overlapping compiled callers. No previous prototype README
measured this root. Earlier `strcspn` prototypes measured analogous nested
scans with a length return, native execution and BPF admission; they did not
execute BPF. This question adds the first-input-match pointer/NULL result
and exact read-order comparison in actual BPF execution. The named leaf
comes from durable `/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc`,
read in place. Its `strchr` body is already inlined. Prepared WK input is
pruned; neither that pipeline nor an isolated whole-image gain is measured.

The source first loads input byte zero. If NUL, it returns NULL without
touching the accepted string. Otherwise it loads accepted byte zero once
before the outer loop. Each input byte first compares against that cached
accepted byte. On mismatch, the inner scan advances through the accepted
string until equality or NUL. A match returns the current *input* pointer.
Failure advances the input pointer and resets the accepted cursor, retaining
the cached accepted byte. Thus the byte-read order differs from a fresh
library search invoked at every input position.

The native original keeps its source instructions and is renamed only for
symbol isolation. An observation clone logs every source byte load through
a native hook. C++ follows GEP/PHI argument origins to label reads as input
or accepted-string accesses. BPF replaces those loads with one-byte
`bpf_probe_read_kernel` calls on stable private map strings, retaining source
branches and pointer arithmetic. Source returns remain pointers: the adapter
stores their full-width integer bits. The controller checks NULL or exactly
`input_base + expected_offset` within each allocation. Cross-guest comparisons
use that offset, with UINT64_MAX representing NULL only in reports/oracles.

The generic cut returns at both actual backedges, resumes at their headers,
and saves seventeen conservative cross-block values. Six adapter slots make
23 words / 184 bytes. It carries both cursors and cached bytes, including
values defined before the nested header. There is no source trip-count cap.
The step, group and entry use zero BPF stack bytes; the diagnostic reader
uses eight. The original adapter uses 32 stack bytes. Inputs and observation
storage occupy a 19,520-byte map, separate from the construction record size.

| Calls per entry | BPF slots / JIT bytes | Processed / states | Reads | Pending | Test-run calls |
|---:|---:|---:|---:|---:|---:|
| 1 | 180 / 978 | 266 / 20 | 463,570 | 458,425 | 464,308 |
| 16 | 243 / 1,263 | 344 / 28 | 463,570 | 28,336 | 34,219 |

Uncut rejects with `-7`, `The sequence of 8193 jumps is too complex.`, after
92,856 processed instructions and 1,106 states. Its construction record is
48 bytes; failed-load sizes are unavailable, recorded as zero. Accepted logs
independently verify `strpbrk_step` and `probe_read`; the group verifies too.
All processed limits remain 1,000,000. Code sizes and verifier work include
diagnostic observation and establish no production performance result.

The 1,961 inputs contain 400 ordered small-string pairs, two guarded
NULL-accepted-string controls, 107 long scans, 24 repeated outer/inner scans,
1,280 byte-value cases, twenty embedded-NUL cases and 128 seeded random cases.
All uninstrumented native pointers equal the observation clone and an
independent first-membership model. Each BPF form returns 1,361 matches and
600 NULLs, preserving 43,082 input reads and 420,488 accepted-string reads.
All byte events match by role, relative address, value and order. The largest
stream has 261,634 events. Both full input arrays remain unchanged.

The extractor separately replays the source's cached-byte scan from each
native trace, checks repeated reads of each address for stable values, and
requires accepted byte zero to be read exactly once for nonempty input.
It verifies absolute result pointers against each allocation base. Every
pending return retains the result sentinel; completed/invalid phase entries
preserve the full map and add no reads. Per case, grouped pending count is
single-step pending divided by sixteen, rounded down. Call totals include
the two phase checks. [Examples](selected-cases.csv) include `ba` / `ab`
returning offset zero, `xyQ` / `Q` returning offset two and empty accepted
strings returning NULL. Embedded NULs stop scans even with later nonzero bytes.

Retained failures are distinct from final completion:

- `-01`: construction aborts with -6 before object emission/KVM. A
  source-only definition count also counted the linked diagnostic reader.
  The unnecessary module-wide count is removed; a stray include-line `+`
  warning is corrected. The shared constructor's unused-main warning remains.
- `-02`: both cut forms admit; native passes, but the compiled controller
  returns 6 with four reported errors in one case. Case 1832 has two
  600-byte buffers, each ending logically at embedded NUL position 511;
  their preceding bytes never match. Single-step execution reaches the
  controller's 100,000-entry timeout with the result sentinel intact. Its
  incomplete trace/result and attempted completed-phase check fail; the
  sixteen-call form completes correctly. This is not a source answer.
- `-03`: only the controller timeout changes to 1,000,000 entries. Both
  fresh guests pass. That case finishes NULL after 261,631 pending single
  steps or 16,351 pending groups. No source bound or verifier budget changes.

A report audit initially expected byte-identical ELF objects across the
timeout repair. The native leaf is identical; BPF ELF files differ in
`.debug_str`, `.debug_line_str` and BTF strings containing the frozen-source
directory (`-02` versus `-03`). Every program/relocation section is identical,
and the only differing string bytes are those directory digits. Raw
`-03/bytecode-comparison.json.gz` retains the section comparison. Both runs
rebuild and execute their own sources; neither reuses a native oracle.
The existing [compilation-boundary](../../../../../archive/lessons/per-function-compilation.md)
and [completion-limit](../../../../../archive/lessons/loop-caps-short-io.md) lessons
record these recurrences.

LLVM/Clang 18.1.3, BPF v3, QEMU 8.2.2, KVM/four CPUs/1 GiB. All guests use
Linux 7.1.8 `b809cfaaf37b-dirty` #63, GCC 13.3.0, built October 3. The stock
diagnostic image is `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`,
SHA-256 `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
It differs from WK's current L1 context. Native executes in guest userspace;
BPF executes in the test-run context.

Finite fixture comparisons are not an all-input proof. Encoded pointer spills
and nofault byte reads do not establish typed string authority, extent,
lifetime or Linux fault behavior. Strings remain stable across entries.
Diagnostic buffer bounds and controller timeout do not bound the source
loops. Same-CPU/context retention and compiled re-entry remain open. No
product change, cycle measurement or kernel-boot result follows. This completes
the twenty-root recorded prototype priority list; those open compiler/runtime
obligations remain separate from these scoped measurements.
