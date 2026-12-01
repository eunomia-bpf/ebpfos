# ACPI name prefixes and segment counting in separate verified steps

Question: can `acpi_ns_get_internal_name_length` be cut into terminating verification units while preserving three loop cursors, incremental output-field writes and the distinction between the postprefix pointer and the scan's final pointer?

WK `221458Z` records `verifier_limit` on **841 overlapping BusyBox recorded-graph closures**; the `184705Z` BusyBox worklist also lists this body. Current STATUS blockers/next layer and all 627 existing prototype READMEs were checked first. Earlier ACPI-map selection inspected this parser but did not compile a cut or run KVM. The original source stack bookkeeping is handled with U's already landed lifetime predicate, rather than repeating that predicate's earlier study.

**Result: 432 original-native calls / 864 compiled comparisons, zero errors.** Each compiled form matches all 132,056 native events and all normalized input bytes. The report independently reconstructs all **55,360 pending records**, including every saved and unused word. This is a complete configured body over private names/info, with zero WK admission or live replacement credit.

| Form | Admission | Verifier instructions processed | BPF slots | JIT bytes | Pending returns |
|---|---|---:|---:|---:|---:|
| Guarded uncut fixture | 8,193-jump limit | 147,430 | — | — | — |
| One step per entry | admitted | 690 | 507 | 2,718 | 52,228 |
| Up to sixteen ordinary step calls | admitted | 753 | 570 | 2,996 | 3,132 |

All checks and the 1,000,000-instruction limit remain unchanged. These are verifier work counts, not execution timings. The fixture comparison supplies no isolated historical WK gain.

## Setup

The actual Linux LLVM body is from `drivers/acpi/acpica/nsutils.c`. `acpi_namestring_info` is 40 bytes: external name at 0, postprefix pointer at 8, internal-name pointer at 16, length at 24, segment count at 28, parent-prefix count at 32 and fully-qualified byte at 36. Private input has 4,096 bytes, info at 32 and the NUL-terminated name at 256. Other bytes, output fields and padding begin poisoned.

Before parsing, the source observes an eight-byte stack object's address, conditionally updates the lowest-stack global, and updates the unsigned maximum nesting level. The object's lifetime ends before every loop. `cut.h` uses the existing generic SSA cut plus the **unchanged landed `prefixLocal` predicate**: complete lifetime end dominating every resume header, with all address uses unreachable from those headers. The original allocation stays at the physical entry. Its lifetime markers, comparison and address store stay on the original initial path; its address never becomes a saved-record address. No product file changes.

C++ performs every LLVM transformation and uses libbpf's C API. The original native function retains actual source loads/stores, original stack object and nine-byte field initialization. A separately observed native clone records effects and must match the original's normalized final input. In the compiled fixture, checked private byte accessors perform matching reads/writes; the nine-byte initialization remains one ordered initialization event. The stack-address store stays a real typed store to the fixed private global slot, with an observation event that contains an opaque marker. No native import, operation or assembly implementation is added.

Native and compiled code run in **separate real four-vCPU KVM guests** using the existing image `.build/wk-typed-store-20261014T092314Z/image/arch/x86/boot/bzImage`, SHA-256 `2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`. Guest Linux 7.1.8 #6 and LLVM/LLD 18.1.3 are recorded in raw. This is WK `093522Z`'s typed-pointer checker image, not the historical full-run image. Existing approved generic extensions remain; no verifier/JIT/kernel change or budget increase occurs. Ordinary sleepable syscall programs use the normal kernel verifier/JIT.

## Exact transformation for workstream U

The canonical 15 blocks are renamed `name.bb.0` through `.14`; raw `scope.ll.gz` preserves their original bodies. There are three loops and three cut edges, enumerated below. Phase 0 executes the original bookkeeping once, captures the external pointer, clears segment count/parent count/qualified byte once and reads the initial name byte. Root-prefixed and parent-prefixed paths are mutually exclusive; either can then enter segment counting.

1. **Phase 1, parent prefixes:** split `.preheader -> .preheader`, now `name.bb.7 -> name.bb.7`, as `source.edge.1`. The iteration first increments and **stores** the parent count, advances the pointer and reads the next byte. Cut only when that already-read byte is `'^'`. Copy word 14 to header-count word 21 and word 15 to header-pointer word 22 before pending. Resume at `.7`: count this already-tested next caret once, store the new count, advance once and read the following byte. Do not replay the previous count store or clear the fields.
2. **Phase 2, repeated root prefixes:** split original block `17 -> 17`, now `name.bb.6 -> name.bb.6`, as `source.edge.2`. Fully-qualified=1 is stored **before** this loop, once. Each iteration advances and reads a byte; cut only when it is another `'\\'`. Copy word 12 into cursor-PHI word 20 before pending. Resume by advancing from that saved, already-read root byte and reading the following byte. Do not repeat the fully-qualified store or reread the saved byte.
3. **Phase 3, segments:** split original `41 -> 33`, now `name.bb.12 -> name.bb.10`, as `source.edge.3`. This edge follows the non-NUL byte's classification, any `'.'` segment-count store, and increment of the byte index. Copy latch-count word 35 to header-count word 26 and next-index word 18 to header-index word 27 before pending. Resume at `.10`, reading at **saved postprefix base word 31 + next index word 27**. Retain the parent count in word 32. No prior character or dot is processed again.
4. Before either prefix cut, the original exit-join words 23/24/25 already hold the latest parent count, byte and cursor. On leaving prefixes, `.8` copies the postprefix cursor to word 31 and parent count to word 32. The segment loop advances an **index**, leaving word 31 unchanged. This is necessary because the final `next_external_char` is the start of the name after prefixes, not the NUL reached by scanning.
5. Original `.14` stores `length = 4*segments + 4 + carats` and the saved postprefix pointer, then publishes void payload zero in word 5 and phase 4. Length/postprefix output stores happen only at completion. Pending keeps word 5's sentinel. Done re-entry returns complete without effects; unknown phase and NULL record return invalid. The sixteen-call wrapper stops on any non-pending status. There is no total prefix, string or retry cap; the controller's 4,096-entry guard is diagnostic and never reached.

The conservative saved record has **36 eight-byte words / 288 bytes / 30 spills**, plus one separate original eight-byte physical stack object. All i8/i32 spill values are zero-extended into their words and truncated when reloaded. Pointer-shaped fixture addresses retain their full bits and feed checked accessors; they grant no live Linux pointer authority.

| Words | Saved definitions |
|---|---|
| 0; 1–3; 4; 5 | Info argument; unused; phase 0/1/2/3/4; completed void result |
| 6–11 | Captured info; initial nesting; external pointer; carat/segment field addresses; initial byte |
| 12–13; 20 | Root next pointer/byte; root header cursor |
| 14–16; 21–22 | Updated carat count, next pointer/byte; carat header count/cursor |
| 17–19 | Updated dot count; next scan index; final `4*segments+4` subtotal |
| 23–25 | Postprefix exit PHIs: carat count, observed byte, pointer |
| 26–30 | Segment header count/index, latch count, terminal count, subtotal exit PHIs |
| 31–35 | Cross-block PHI reloads: postprefix pointer/count, scan index/count, latch count |

[saved-state.csv](saved-state.csv) lists each word, its exact demoted SSA name and original type. [boundaries.csv](boundaries.csv) records all predecessor copies and resume positions. The report models each assignment and compares all 64 captured words at every pending return, including the 28 unused trailing words.

## Result and what it teaches

The 432 plans include unprefixed/root/parent paths; prefix lengths 1/2/7/17/63/255 and sixteen 1,024-prefix cases; empty, ordinary, dotted, consecutive-dot, trailing-dot and high-byte suffixes; and four unsigned nesting/stack-minimum settings. Long dotted names contain 257 bytes. The parser counts separators; these fixtures do not claim to validate the whole ACPI naming grammar.

Native executes 19,032 parent edges, 19,032 root edges and 14,164 segment edges. It records 53,436 character reads, 24,664 source writes, 3,128 separator updates, 216 actual lowest-stack updates and 216 nesting updates. There are 56 empty-postprefix and 52 high-byte cases. Each compiled form reproduces the exact ordered events, final output and input-byte prefixes checked by the controller. Maximum pending returns are 1,026/64. Done/invalid re-entry and pending-result checks pass.

The compiler lesson is that the prefix's observed byte/cursor pair, its incremental field writes and the later scan index have different lifetimes. A cut after the taken edge preserves the already-read prefix byte without rereading it; a segment cut preserves the postprefix base without replacing it by the scan cursor. Source stack storage belongs to initial code, not to SSA spill enumeration. U's existing lifetime predicate is reused; this prototype adds no new predicate or encoding refinement.

Stored stack addresses are **opaque observations**. Both native and compiled tests check the taken update branch at initial thresholds 0/all-ones, and compiled tests check stability over returns. They do not assert numerical cross-guest address equality, intermediate stack thresholds or live stack-pointer correspondence. Cross-guest parser pointers are normalized only within the private input. Live ACPI objects/field authority, context and lifetime across re-entry, simultaneous users and compiled-runtime scheduling remain open. WK gain is zero.

[Short analysis](analysis.md), [measurements](measurements.csv), [native](native.csv), [comparisons](cases.csv), [coverage](coverage.csv), [byte coverage](byte-coverage.csv), [attempts](attempts.csv), [code comparison](code-comparison.csv), [priority](priority.csv), [context](context.csv).

Compressed raw: historical source inspection `results/proto-acpi-name-length-20261013-preflight/`, then `results/proto-acpi-name-length-20261014-01/` through `-05/`. First KVM pair `-03` already matches, but its uncut form stops at a NULL-record refusal. `-04` exposes a fixed-allocation placement error on the host. Final pair `-05` retains the corrected control and explicit native stack-branch checks; measured native and step/group executable/relocation sections are unchanged from `-03`. Canonical IR/BTF/images are reused in place, raw is compressed and temporary work removed. No whole-image batch runs.

```sh
python3 experiments/proto/archive/loops/acpi-name-length-verified-steps/run.py --out results/proto-acpi-name-repeat
python3 experiments/proto/archive/loops/acpi-name-length-verified-steps/extract.py --raw results/proto-acpi-name-repeat
```
