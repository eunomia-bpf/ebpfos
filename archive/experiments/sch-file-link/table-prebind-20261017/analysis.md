# Scheduler immutable tables before native binding

Linked in place remains **239/827**, with zero new links from this rule:
core92/331, fair27/87, rt5/42, deadline17/76. [All23 file ratios](files.csv)
retain the latest independently executed RT scheduler set. RT's later
[339-function publication](../../../../experiments/rt-live/log-retry8459-analysis.md) adds one
non-scheduler function and leaves those239 scheduler entries unchanged. No
file is complete. This is a six-function check, not a whole-image batch.

One generic C++ constant-table rule removes the first rejection in all six
compiled `pelt.c` bodies: the pipeline folds immutable source data before
native storage binding removes its initializer. Bounded integer reads use
ordinary private read-only literal storage rather than a long scalar selector.
The existing matcher checks actual initialized storage, exact scalar types,
non-interposition, defined cells, and nonvolatile/non-atomic loads. Known bits
or a dominating unsigned comparison must bound the one unit-scale index;
negative narrow sign extensions cannot enter the pool. Other indices retain
the existing scalar-selector behavior. The source allocation and any address
uses remain; only compile-time integer constants are shared as generated
program data. There are no copied mutable Linux objects, function pointers,
new checks, helper calls, verifier permissions or budget changes. Repeated
passes preserve the generated pool.

In the final four-CPU/4GiB KVM guest, all six named bodies are independently
admitted. One complete program, `__accumulate_pelt_segments`, loads. The other
five programs reject in their real `__do_trace_pelt_*` providers, at the native
`__SCT__tp_func_pelt_*` call: `arg#0 pointer type UNKNOWN must point to scalar,
or struct with scalar`. Those are P/V argument-contract failures, not missing
source bodies. [Exact before/after verdicts and instruction numbers](functions.csv)
and [complete preparation results](preparation.csv) retain all real providers,
with zero missing providers. Twelve final logical loads require17 actual
attempts, including five saturated-log retries. The earlier scalar-selector
candidate has a separate retained guest with12 logical loads/17 attempts;
it also removes the six original stops and admits one graph. [Loader receipts](loader-receipts.csv)
distinguish both guests. Neither guest executes the loaded functions.

The admitted scalar function has no matching symbol, including compiler
suffixes, in either the actual admission image or RT's latest execution image.
[Native symbol searches and image hashes](native-entry.csv) are retained.
Its absence is consistent with inlining/elimination, but no native entry was
invented. RT receives its [retained provider triple](provider.csv), suitable
for compiled callers; there is no eligible native entry or activation claim.
The five other programs remain refused. This yields **one complete admission,
zero new functions linked in place**, not six newly linked functions.

The original scalar function, its first scalar-selector candidate and final
literal-pool candidate occupy33,331 and33 BPF instruction slots respectively.
[Final source-object sizes for all six units](code-size.csv) also show larger
other units after the earlier pass exposes more transformations; these totals
are not matched root-only JIT or runtime costs. No function-hit, kernel
differential, native caller execution or per-call cost claim is made.

The new compiler controls check three bounded cases, two pool refusals,
one shared literal pool, preserved source-address identity, complete IR
idempotence (apart from the printed ModuleID filename), and768 host value
pairs. Existing table controls add2610 host observations and retain pointer,
modular-index, mutability, weak-storage, volatile/atomic and undefined-cell
exclusions. Nine pipeline tests pass. The original Linux scalar body and
candidate agree on131520 bounded host input combinations, using an adapter
that preserves its actual LLVM calling convention. These are host compiler
checks, not a kernel execution proof. [Controls](controls.csv),
[bounded host comparison](host-controls.csv).

The source units are exact members of WK's221501 run, named by their
[input hashes](source-inputs.csv). Only the constant-table plugin and its
early scheduling differ between the final paired arms. Both table plugins
were rebuilt from complete retained source/header trees; all other tools
come from the frozen earlier SCH compiler bundle, including the earlier
type plugin, rather than current main's later U private-spill changes.
[Tool hashes](tools.csv) identify that mixed frozen compiler honestly.
LLVM18.1.3 targets BPFv4. Actual admission Linux is7.1.8 build6;
vmlinux SHA256`77147199900a2fd1f139f490406ee554faa4e99f512a7d06b140c6dc843441bd`,
boot SHA256`aeda2428a840a13c3a661bbb34bcd439255c63a45771f7aba73cd34dd72f8ced`.
Approved typed-store/global-argument checks remain. Its historical2048-subprogram
ceiling differs from upstream256; the instruction and state budgets and
all verifier semantics are unchanged. The image provides admission evidence,
not RT activation evidence.

Before taking this rule, source/compiled IR diagnosis of nine callback failures
found stores of six actual Linux function addresses. All six checked
`__ebpfos_function_ref_*` exports are absent from the inspected compiler catalog.
[Per-caller address/export rows](callback-addresses.csv) route that class to
P/SC. Merely making BPF functions static would not supply the real Linux
address or satisfy typed pointer storage. These nine rows have no fresh
admission or execution credit in this run.

Raw output, both KVM guests, commands, source bodies, before/after compiler
and header snapshots, all emitted objects/fields, and failed initial control
attempts live under `results/sch-table-prebind-20261017-12/`. Initial test
development caught missing narrow-index recognition and a byte-level
bitcode comparison affected by ModuleID; the final controls check the corrected
implementation and complete normalized IR. [Counts](counts.csv) and the
[checked input archive](archives.csv) retain the small extracts. The exact
admission image is also retained in
`results/sch-callee-closure-20261016-08/image.zip`. Owned scratch pending
post-push retirement; prior provider artifacts remain available.

After the evidence commit was pushed, a second full CRC readback and byte comparison of all2,382 scratch files passed. The archived image hashes also match the actual KVM image. Removed only `.build/sch-table-prebind-20261017-12`: 253,042,688 allocated file bytes; 0 SCH build trees remain. Raw output, complete compiler inputs and every prior provider path remain. [Retirement extract](retirement.csv).
