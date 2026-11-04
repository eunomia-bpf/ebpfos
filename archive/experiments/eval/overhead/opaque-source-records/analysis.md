# Opaque source arguments blocking RQ2

The source linker can now compose an ordinary C definition whose opaque
pointer argument is used only for equality tests or is unused. It still checks
the logical source types and register interface, and retains argument
evaluation. This removes a false requirement for field layout before source
composition. Loads, stores, ordered comparisons, address encoding, forwarding,
other address spaces and by-value incomplete records remain refused by this
rule. Ordinary compiled imports retain their previous requirements.
[Host controls](host-controls.csv).

On the actual configured Linux source, `atime_needs_update` now joins both
original `make_vfsuid` and `make_vfsgid` bodies. Its complete load then stops at
the missing `ktime_get_coarse_real_ts64_mg` import. No time or new entry
execution is claimed for that caller. The fifteen-name replay retains all
three complete admissions; fourteen compile, with no additional admission.
The separately compiled `make_vfsgid` admits, but is not a new witnessed
function price. The unrelated spin-lock source mismatch still refuses.
[Joins](source-joins.csv), [every source outcome](source-outcomes.csv).

A representative differential uses separate native and compiled KVM boots.
The same original caller and provider run 1,025 NULL/non-NULL comparisons with
varying scalar inputs. Every return and argument-producer count agrees with
the expected result in both boots. The native executable independently links
the original modules; the compiled form uses the product source linker, the
existing BPF argument pass and LLVM BPF code generation. The loaded BPF
program has BTF ID13. Opaque addresses travel through the existing scalar
argument storage, without granting access to their pointees. The verifier
processes105,057 instructions within its unchanged one-million limit.
This is a compiler differential fixture, not an original kernel entry timing
or an execution of the blocked atime caller. [All eight KVM arms](differential.csv),
[fixture builder](build_fixture.py), [C++ loader](fixture.cpp).

Eighteen host controls pass, including ordinary/BPF import refusals, source
type mismatch, missing debug types and incompatible argument shapes. The
unused/identity cases check8,194 return, producer-count and unchanged-memory
states. The preceding source-closure control also passes1,025 return/state
pairs and confirms unchanged default output bytes. These host checks are
diagnostics; the final two KVM boots supply execution evidence.

The failed attempts are retained. Initial fixture assembly lacked a pointer
base type; missing call locations then caused LLVM to discard debug types;
the next object hit the known `license` symbol/section collision. The first
compiled boot lost optional BTF because parameter names were absent and ran
out of diagnostic log space. Adding proper parameter debug records exposed
the real opaque-pointer callable refusal. A standalone argument-pass command
had left the module target as x86, so it performed no BPF lowering. With the
BPF target set, verification advanced but its transient log exceeded1 MiB.
The final loader uses an8 MiB heap log, as the existing admission tools do,
and requires a nonzero loaded BTF ID. No verifier budget changed. A redundant
attempt to rebuild the unchanged argument plugin lacked the libbpf include
path; the final run uses the existing frozen plugin instead. Earlier native
passes and all three refused compiled boots remain separate from the final
pair; no failed attempt is credited as compiled execution.

Raw: `results/u-overhead-unused-source-records-20261019/` retains commands,
source/provider refusals, host controls, and the eight KVM transcripts.
`identity-source.tar.gz` freezes the tested C++ linker and dependencies;
`fixture-final-inputs.zip` freezes the final fixture, loader, selected source
inputs and consumed objects. `report-inputs.zip` freezes the extractor and
report inputs. Borrowed frozen BPF passes and their sources remain in
`results/u-overhead-reg-not-init-20261019/compiler-source.tar.gz`; the previous
linker remains in `results/u-overhead-source-closure-20261019/current-linker-source.tar.gz`.
LLVM18.1.3 and the inherited L1 Linux7.1.8 image are used. No whole-image batch
or canonical IR/BTF/image copy ran. Source annotations added: **0**.

RQ2 remains **218/279 matched body comparisons**, with61 missing prices and
the preceding196 main KVM boots/4,308 workload windows unchanged. These
diagnostic/admission boots add no timing observation. WK acceptance of this
generic compiler change remains pending. The latest source stops above extend
the historical outcomes in the [scale report](../../../../../experiments/eval/overhead/scale-analysis.md).
