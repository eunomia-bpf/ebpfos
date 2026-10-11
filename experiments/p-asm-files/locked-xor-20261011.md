# Locked byte and halfword XOR

[Counts](locked-xor-20261011.csv), [original bodies](locked-xor-20261011.selected.csv),
[paired records](locked-xor-20261011.cases.csv), [controls](locked-xor-20261011.controls.csv)
and [all 120 extents](locked-xor-20261011.assembly.csv) cite
`results/p-locked-xor-20261011/`, archived as `results/p-locked-xor-20261011.tar.gz`.
LLVM 18.1.3; KVM image built from kernel `739db8dfb` plus the two-file
locked-XOR patch published in `743b4ca42`; unchanged verifier limits.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| MC LOCK XOR8/16 immediate/register forms; exact-width atomic destination and SF/!SF result | **0 measured originals; 15/20 now compile** in scoped WK stages; whole-image credit pending WK | **1,024/1,024 separate native/eBPF KVM matches**, 27 memory/context controls pass, 34 host checks pass |

The 20 first-XOR stops come from WK `081925Z`. Four reach the existing BPF
stack limit; one reaches an unbound CALL result. `folio_unlock` and
`folio_end_read` compile to 10/15 instructions; normal WK load attempts stop
at unresolved `folio_wake_bit` BTF before verification. Neither executes.
Native emission performs one locked byte/halfword XOR, captures its SF with
SET/MOV, and clears proof scratch R3. Ordinary proof loads/stores retain the
actual source width, bounds, scalar store checks and function field authority.
Descriptors register once with an ID-scoped filter preserving allowed contexts.
The family covers literal/input masks, Linux lock metadata, odd halfwords and
all neighboring bytes; NULL/map-end and unmarked-entry controls reject.
These sequential tests do not measure contention. Initial literal-codegen and
incorrect inherited-summary diagnostics remain in raw alongside repaired runs.

All 120 real extents run together: **35 lifted / 47 aliases / 38 unavailable**,
plus five caller variants; no lost definitions. Context/ABI obligations remain
open. The overlay, matching compiler plugins and image/BTF are under
`.build/p-locked-xor-20261011/` for WK. No separate whole-image batch runs here.
