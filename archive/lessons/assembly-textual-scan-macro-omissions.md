# Unexpanded assembly macros disappeared from the instruction inventory

A source scanner that recognizes only literal instruction tokens or quoted inline templates can omit real assembly hidden behind macros. Reconciling its emitted rows cannot establish that it saw every source operation. [October 3 scan limits](https://github.com/eunomia-bpf/ebpfos/blob/33455a62/experiments/a-asm/STATUS.md).

## What happened

On October 3 at 08:22 UTC, [f1a992aa](https://github.com/eunomia-bpf/ebpfos/commit/f1a992aa) documented five assembly-file lines whose instruction began with token pasting or a macro parameter. The first-token regex did not allow a leading backslash, so the atomic64 and entry-file sites produced no instruction row. Their literal and expanded forms were described as miscellaneous; that did not make the omitted observations zero. [Whole status at that revision](https://github.com/eunomia-bpf/ebpfos/blob/f1a992aa/experiments/a-asm/STATUS.md).

At 18:44 UTC, [33455a62](https://github.com/eunomia-bpf/ebpfos/commit/33455a62) documented the inline counterpart: 35 arch/x86 asm statements had no literal template string. These included register bindings, empty barriers and macro handles; only an estimated six to eight CALL_NOSPEC or __HYPERCALL sites represented residual real instructions. The scanner omitted them rather than classifying them as miscellaneous. The estimate is the historical report's bound, not a decoded instruction count or a KVM result. [Whole revised status](https://github.com/eunomia-bpf/ebpfos/blob/33455a62/experiments/a-asm/STATUS.md).

## Root cause

Both scanners read source before preprocessing. One required a recognizable literal first token; the other required a quoted instruction template. Inference: totals reconciled over already emitted rows, leaving discarded source statements outside the check. Register bindings and empty barriers also show why counting every asm spelling as an instruction would introduce false positives. [Assembly-file limit](https://github.com/eunomia-bpf/ebpfos/commit/f1a992aa), [inline limit](https://github.com/eunomia-bpf/ebpfos/commit/33455a62).

## Options and trade-offs

Keeping a textual scanner with explicit residuals was cheap and preserved its historical inventory, but could only prioritize investigation. Adding backslash or macro-name cases would cheaply recover some rows while still guessing expansions and operand semantics. Counting all no-string statements would incorrectly count register allocations and empty barriers. Using the configured compiler input, macro expansion and decoded instructions requires more compiler work and follows what Linux actually emits; generic LLVM MC compilation also has to preserve operands, flags, sections and exceptions before stock admission. None of these static counts demonstrates acceptance or runtime performance. [Reported choices and limits](https://github.com/eunomia-bpf/ebpfos/blob/33455a62/experiments/a-asm/STATUS.md), [current compilation design](../../docs/design.md).

## Decision and rule location

The era documented both omissions as textual-scan limits instead of repairing the census into a compiler. The general macro coverage problem remained unresolved by that inventory. Today's [design Compilation and Measurement](../../docs/design.md) places actual machine-instruction semantics in the compiler and separates emitted, admitted and executed work; [implementation](../../docs/implementation.md) prioritizes real whole-image failures. Complete configured-source lifting remains **open**; these historical scans are evidence, not its completion metric. [Retained end-of-era status](https://github.com/eunomia-bpf/ebpfos/blob/a17d2eae/experiments/a-asm/STATUS.md).

## Notice it early

Account for source statements rejected before row emission. Include a pasted assembly mnemonic, a whole-template macro, a quoted instruction, a register binding and an empty barrier, and compare them with configured compiler output. Keep unknown expansions explicit; self-reconciling row sums cannot detect missing statements. [Concrete historical omissions](https://github.com/eunomia-bpf/ebpfos/blob/33455a62/experiments/a-asm/STATUS.md).
