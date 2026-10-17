The actual constant reject arguments to `strcspn` bound its inner scan without
bounding the containing input scan. Canonical IR has five direct literal calls:
three use space, two comma. `sysrq_sched_debug_show` and `dump_stack_print_info`
are in WK's `184705Z` BusyBox worklist, each on 841 overlapping paths. The
remaining callers are source controls. The unrestricted `strcspn` body still
fails; original WK/BusyBox admission gain is zero.

C++ replaces a selected clone's reject operand with the actual immutable
source global. Two LLVM peels, with LCSSA preserved, and ordinary folding
remove the inner loop. Read adapters are installed afterward, retaining all
mutable input accesses. The earlier generic two-cut graph is the control.
The new question is the cost and state of removing only the finite inner scan.

Separate native/BPF KVM guests complete **1,154 originals / 2,308 comparisons,
zero errors**. Generic execution matches all 32,766 native reads. Specialized
execution retains exactly the same 16,400 input reads and removes 16,366
immutable reject reads. Full input/reject bytes remain unchanged after every
step. Every pending call preserves the result sentinel and native input-read
prefix. All 14,698 specialized pending frames have all 128 words and all four
control words independently reconstructed from source scan positions. This
includes the source exit-PHI predecessor store and zero unused tail. Generic
frames receive only common-envelope/unused-tail/control audits, plus source
read-prefix and full input checks; no full generic spill model is claimed.

The verifier independently checks every emitted step and reader, with the
1,000,000-instruction budget unchanged. Uncut generic rejects at 8,193 jumps
after 87,396 processed instructions. Generic → either specialized form:
**261→157** processed instructions, **184→112 B** saved state,
**155→107** BPF slots and **832→545 B** JIT code. Over the same 1,154 inputs,
pending returns fall **29,944→14,698**, removing the 15,246 inner-loop returns.
Maximum pending returns fall 2,045→1,022. Each specialized form runs 577 inputs;
combined counts compare with the generic form's 1,154. The 35,888-byte map is
fixed diagnostic capacity, separate from the record size. No timing claim.

Three compressed raw roots retain the complete experiment:

- `results/proto-strcspn-literal-20261014-discovery/`: C++ scans only actual
  calls to the selected function, records literal global/offset/caller data,
  and extracts only that original body and the two global initializers.
  Canonical IR is read in place; the selected compressed IR is 2,779 bytes.
  No verifier or guest runs in this phase.
- `results/proto-strcspn-literal-20261014-preflight/`: all four BPF forms and
  original/observed native bodies emit successfully. Both constant inner
  scans fold, leaving one loop and a 14-word record. No KVM requested.
- `results/proto-strcspn-literal-20261014-01/`: the first full pair succeeds.
  It preserves construction sources, IR, objects, kernel/compiler identity,
  admission logs, native inputs/oracle, compiled events and pending records.
  Large binaries are compressed inside each guest and compressed again by
  the retained transport. The final independent report passes.

Actual image SHA256 `2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`,
Linux 7.1.8 #6, Ubuntu Clang/LLD 18.1.3; four vCPUs/1 GiB per guest. This
image includes approved generic typed-store/global-call contracts; verifier
checks and budgets stay unchanged. Original native calls and BPF execution
run separately. Canonical IR/BTF/images are reused, and no `.build` tree is
created. All temporary work is removed.

README maps the exact cut, every saved word, cached-byte resumption and
completion. Adjacent CSVs retain measurements, caller selection, all cases,
phase counts and emitted definitions. Python's fixed source scan model is
report code, not a runtime interpreter. A compile-time literal fact is required
at the call; passing arbitrary reject data to a specialized form would change
semantics. Live pointer/lifetime/concurrency contracts and runtime resumption
remain open. There is no product change, whole-image run, native entry or
new KOperation.
