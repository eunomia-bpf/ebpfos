# Mixed-width subtraction and preserved zero behavior

The generic pure subtraction rule now supports counter widths different from
the remainder. The real `iter_div_u64_rem` loop has a 64-bit remainder and a
32-bit quotient counter. The compiler keeps the full-width quotient for the
remainder and converts the count to each accumulator's original width before
constant-step multiplication/addition. It also repairs a source-semantics trap:
when the divisor is not proved nonzero, the original pure zero-divisor loop
remains and no division or final output store executes on that path.
[Rule and argument](../../docs/idioms/subtraction-loops.md).
No function-name case, cap, kernel change or annotation is added. U annotations
**+0 / 1 total**.

[CSV extract](mixed-subtraction-20261012.csv): **zero original admission gains**;
WK containing acceptance remains pending. The first width-only candidate
independently admitted the original global at 19 processed instructions, but
that acceptance is **withdrawn as source-faithful**. The already-recorded
[zero counterexample](../../../experiments/proto/archive/native-abi/division-recurrence-collapse/analysis.md) shows
why the saved lowered `mustprogress` flag cannot erase the actual source loop.
The initial positive-only native comparison did not test zero and could not
justify that removal. Its raw successful load and finite records are retained,
with the candidate explicitly marked withdrawn.

The corrected rule retains the zero backedge and removes incompatible progress
promises. A same-guest compact-log pair reports the old original as E2BIG at
**1,000,001 processed instructions**, and the corrected global as EINVAL with
**infinite loop detected at instruction 14**, after **17 processed instructions**.
Neither rejected program is executed. Earlier level-2 baseline attempts return
ENOSPC with a saturated trace containing the same processed-limit message;
they remain separate from the complete compact retry. The diagnostic loader
uses the ordinary product loader's field authority and exclusive internal-map
preparation, changing only log level to statistics and capacity to 64 KiB.
Verifier limits and checking are unchanged.

A test-only caller checks D!=0 and gives the unchanged corrected math body
static linkage. This diagnostic admits at **34 processed instructions**, two
states; it is **not independent global admission** or
a source guard added by the compiler. Four-vCPU KVM executes it, while a
separate native Linux guest executes the original selected source IR. All
**1,026 records** match quotient, remainder, input words and guard words, with
zero errors. Two native cases really execute more than 2^32 source subtractions:
`(2^32+5)/1` returns quotient 5 and remainder 0; `UINT64_MAX/UINT32_MAX`
returns quotient 1 and remainder 0. Divisor zero is never executed. The native
userspace projection removes only kernel function-entry profiling; original
arithmetic and empty tied-operand assembly remain. This compares the math
routine, not kernel timer execution or all callers.

Host diagnostics cover **32 accepted width/step forms**, **three refusals**
(store, effectful call and variable increment), and **two preserved zero forms**
with and without saved progress promises. All **4,096 finite host comparisons**
match. Existing constant-count and exact-count tests pass against the final
header. These diagnostics do not replace the KVM execution. A real all-caller
nonzero proof, or another faithful model of the zero path, remains needed for
independent global admission.

Paired compiler products differ only in this header; the old pass rebuilt from
the same frozen dependency tree reproduces the complete baseline ELF
`a24eef29722e3de496fa6910892ab76af0d5792ef5753e7cff90725d7fdcf241`.
Corrected global ELF:
`2cc978dd11a5cb132eb0f5407bcddac995e9f930b5329e6a9894d2552efdc1ef`.
Positive static diagnostic ELF:
`27a504fd3f691caee51231c88ec96df4124e7e00609e5d2b9ef7086f20cecfa4`.
The withdrawn initial global ELF is
`661bff91b5ad289b7f0cd676045496cd95f9267cea7bf9c78d1e869c0edf610c`.
`compiler-pair.json.gz` and `initial-compiler-pair.json.gz` keep these distinct.

Raw: `results/u-subtraction-followup-20261012/`, compressed selected source,
frozen headers/plugins, compiler diagnostics, objects, verifier/JIT output,
KVM commands/consoles and complete records. LLVM **18.1.3**. All guest command
records identify actual private L1 image
`b50432c09d3abed1adf8f01cf06aa01922f6dcd138ef30f03f95d3a783734dbc`
(Linux 7.1.8 #9, PREEMPT), and separate native image
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
The shared V image path was rebuilt during source preparation: the earlier
queried vmlinux hash was `80371effedd7c55f22b3ae026076da3b7a857081b7ad083fe4a52e5d97d10608`;
the post-check file is `944e70d9adeb8629b99db6711193c18cc927207e926b55430ece48c584e8ef6f`.
No matching fixture-free revision or stable source/image pair is asserted.
The actual same-guest arithmetic comparison remains scoped to the loaded bytes.
`identities.json.gz` records post-check files separately. No canonical IR, BTF
or image was copied and no whole-image batch ran.

[Priority memory review](priority-memory-obligations-20261012.md) records the
zone's real recursive layout discrepancy and ring's actual NULL construction.
Their writable producer, bounds and publication/nullability proofs remain open.
Latest completed WK `082200Z`: **17,932 compiled / 3,176 own admitted /
2,866 closed**, +101/+0/+0 with no admission/closure losses versus `032234Z`.
This repair postdates that frozen run. The preceding narrow-atomic body also
awaits an affected-body WK measurement; later six-hub 0/0/0 checks do not measure it.

[WK containing check `f4cc0ca299b0`](../../history/wk-runs/wk-hubs-20261012T130923081084Z.md)
uses fixture-free image `5685a9928bbe`: fixed six-hub delta **0/0/0**, zero
diagnostic changes. Zone and ring retain their nullable-memory/descriptor
rejections. Its 13 real units do not include `iter_div_u64_rem`; this readback
checks the core set but does not accept or measure the affected arithmetic body.
