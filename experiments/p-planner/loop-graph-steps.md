# Continuations for nested loops and read-only pointer walks

## Implementation

`p-loop-steps` now falls back to a graph split when the existing single-loop
lowering cannot describe a root. Every natural-loop backedge spends one shared
64-backedge budget. On a yield, the compiled function saves a header ordinal
and live LLVM values in the existing L1 frame (at most 64 bytes). Re-entry
resumes the original header. Source exit predicates, side effects, prelude
snapshots and the native final return remain intact. The entry publishes its
native result only after completion. Derivable bounds retain numeric iterators.

The pass plans all headers before mutation and repairs SSA after installing all
resume edges. A full-width SSA budget preserves the stock verifier's scalar
range through spills; an initial 32-bit stack counter still received an
infinite-loop rejection. Both diagnostics are retained.

Loaded pointer snapshots require current native BTF pointee metadata, offset
zero, address space zero and recursively read-only uses. Resume uses stock
`bpf_rdonly_cast`: an untrusted read-only BTF view, with no write/trusted-pointer
or acquired-reference authority. Stack storage, opaque calls, resource scopes,
irreducible CFGs, multiple latches and oversized frames remain unsupported.
The existing single-loop path continues to reconstruct affine argument pointers.

PAUSE is lifted by LLVM MC opcode into an empty side-effecting compiler memory
barrier. It is a spin hint with no architectural state change, not a fence or
an opaque KOperation. Streams containing other instructions, prefixes, data or
section switches are left alone. The former exact `kop_pause` rule is removed;
its ready template is retained as a native regression fixture.

## Verification (2026-10-06)

Seven native graph fixtures pass 7,000 comparisons: nested/sibling loops, breaks,
early returns, retained volatile scalar/pointer snapshots, prelude once, and
boolean native-result publication once after completion. A direct-input pointer
PHI fixture checks that the private step drops the source nocapture promise
when pointer bits escape into its saved frame; restored pointers also drop
the source invocation's noalias promise. Two negative fixtures
reject unknown pointer types and writes through captured pointers. LLVM
verification and BPF emission pass. Existing step/entry differential tests pass.
PAUSE passes 200,000 native comparisons, including the exact formerly ready
form and varied spacing/multiple instructions; fences and exception sections
remain untouched.

On R's instrumented Linux 7.1.8 / kernel `9acfc86b3` image, LLVM 18.1.3:

| Matching one-function cut | Compiled | Stock admitted | Bound / clean running |
|---|---:|---:|---:|
| Control `hrtimer_active` | 1 | 0 | 0 / 0 |
| New graph + MC PAUSE | 1 | 1 | 1 / 1 |

The control fails `infinite loop detected at insn 7`. The new object has two
headers and a 24-byte frame. The exact admitted object runs with one compiled
call, zero fallback and no divergence; BusyBox native control matches. This
single observed native call does **not** establish that the guest took a yield.
Yield/resume semantics are exercised by the native differential fixtures.
All guests use real KVM, the shared guest lock and 2 GiB memory.
Image SHA256: `5eddfcaf493bb3f28857db619b6c917a7dd5fbf4ce995790c3d42ffe1fca3f16`.

The earlier canonical 9ac image separately confirms admission 0 -> 1, but
lacks `/dev/ebpfos-cohort`, so its composition attempt failed. A mismatched
KOperation-ID attempt and the 32-bit budget rejection are recorded diagnostics,
not execution evidence.

## Complete matching cut cohort

| 981-root arm | Compiled | Stock admitted | Bound | Clean running | Compiled calls |
|---|---:|---:|---:|---:|---:|
| Control | 755 | 23 | 23 | 20 | 2,066 |
| Graph + MC PAUSE | 755 | 24 | 24 | 22 | 6,027 |

Measured change: **+0 compiled / +1 admitted / +2 observed running**.
`hrtimer_active` is the only new admission and runs 12 times, zero fallback.
All 23 previous admissions remain; their candidate/control ELF objects are
byte-identical. The other newly exercised function is **kernfs_active**, 32
calls versus zero in control, with an unchanged object. Its coverage change
is not a causal compiler gain. The attributable running gain is one function.
No compiled or admitted function was lost. Both stock-load and composed
four-vCPU/2-GiB KVM runs complete with exit zero, native BusyBox output equal,
zero fallback and divergence -1. The difference in total call counts is not
attributed to the compiler rule.

Three roots get graph splits. `ktime_expiry_to_cycles` remains rejected for
`R3 type=scalar expected=fp`; `ktime_get_coarse_real_ts64_mg` remains rejected
for the time effect's UNKNOWN output pointer. The two writable tree walks
still need persistent typed writable state; no authority is fabricated.

The initial copy was taken during R extraction: it omitted 250 roots and had
59 stale units. The final replay freezes R's complete cut (970 available units,
11 extraction failures), compares unit hashes, rebuilds 309 control inputs and
all available candidate inputs. Three invalid no_cfi units still fail lowering.
Every graph-transformed root was rebuilt after dropping private-step argument
capture/alias promises. The orchestration snapshot includes the new C++ header.
No missing unit is reported as a compiler gain or regression.

## Remaining assembly surface

There are **zero** `Not supported instr: <MCInst N>` error sites/roots in this
matching replay. Operand/constraint failures occur before usable MC opcode
binding; they are not silently counted as lifted instructions. The recorded
first-error surfaces are:

| Surface (not a whole-tree opcode inventory) | Affected roots |
|---|---:|
| Invalid x86 register/token | 39 |
| Fixed CX constraints, output / input | 15 / 3 |
| Fixed RSP output | 7 |
| Fixed AX constraints, output / input | 1 / 3 |
| Section-patched SHR32 operand | 4 |
| ES segment MOV32 operand | 1 |

Sites cannot be reconstructed reliably from these first errors. The section
and architecture surfaces remain with U/Q; user-access thunks must preserve
faulting/partial-write semantics and cannot be replaced blindly by probe writes.
Raw first errors and MC-stop census are retained, not an invented opcode count.

Latest previously completed R headline: **990 roots, 764 compiled / 23 stock
admitted / 21 clean running**, kernel `636e0e8a3`, producer `859b5dff`, raw
`results/r-unified-636e-providers-20261005.tar.gz`. That is a different pin;
the one-function matching-image gain above must not be added to its counts.

Raw evidence: `results/p-loop-live-20261006.tar.gz`. Source pin for this pair is
981 functions / 9ac; the current M2 992 / c850 pin awaits R integration.
No product Python generators, source/IR regular expressions, custom verifier,
verifier-limit changes, kernel builds or bytecode repairs are used in this step.
