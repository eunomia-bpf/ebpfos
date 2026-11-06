# Shared Source unit cache qualification

The shared store is the production default as of 53dc515a6b. Every ordinary
compile-source call uses /workspaces/store/source-units with per-unit and
per-stage locks. --unit-source-root selects retained compiler sources when a
diagnostic needs them; no environment override is needed for production.

qualify.py selects two real rung 1 units: trace_raw_output_initcall_start and
__probestub_initcall_start. Three private builds wrap the existing
StackRecordChoices pass. The base and comment variants run the original pass;
the change variant additionally writes a module flag for a function containing
a nonintrinsic call. The stub's IR stays unchanged. The diagnostic compares every
resulting object byte for byte against the ordinary compiler and asserts the
actual cache execution counters. It adds no production pass or check.

At commit 00870ec3faa, qualification.json records zero object differences:

- Two concurrent callers executed each lowering/backend stage twice in total,
  once per unit. The other caller waited 5.997 seconds and restored both results.
- A comment-only source edit and rebuild executed zero lowering/backend stages.
  Both terminal records were reused; compilation-metrics.json reports 0.535 s.
- The real pass edit reran stack-records for both units, reused all preceding
  stages, and ran each of the five later stages once. The unchanged unit reused
  every later stage. Final object differences remained zero.

The source fingerprints use Clang's raw lexer and Ninja's actual source/header
dependencies and flags. Comments and positions are omitted; directive boundaries
and the spacing that distinguishes function-like macros are retained. Stage
receipts key their immediate input bytes, so an unchanged result cuts off later
work. File hashing and blob publication stream rather than retaining whole
objects in Python. Unit locks share terminal work; stage locks share individual
commands even across different terminal pipeline keys.

Queue job 6 compared 256 real units: zero object-byte differences and zero
per-function record differences. compilation-metrics.json reports 498.608 s
for the fused baseline and 520.131 s for the checkpointed cold candidate.
A warm imported replay took 2.878 s, reused all 256 units, and executed no LLVM
or backend commands, with zero object or record differences.

Task 3 migration recovered its terminal receipts and compressed cache blobs.
It imported all 21,209 units with zero missing entries; original object bytes
were normalized with the same production pack_object operation. The latest
fine-key reindex reused that import without recompiling or restripping:
168.364 s and peak RSS 255,750,144 bytes. Reports are at
/workspaces/store/source-import-fine-keys/import.json and
/workspaces/store/source-store-warm-256/comparison.json. Retain task 3's original
cache and inputs until the campaign replacement exists.

A backend-only CPU flag probe restored the final LLVM prefix for both real
units and executed codegen twice, with zero LLVM stages. Its metrics report
5.294 s at /workspaces/store/source-backend-flag-proof/backend.json.

TOOLBUILD's retained replay report is also not a pass: 12/37 production tools
match and 25 differ. For abi.so, the same-size ELFs differ in build-id, relocation,
text, symbol and string sections, including symbol order. These differences still
need explanation and correction before claiming tool byte equality.


The 2026-11-06 key review found that the whole-tree toolchain hash keyed only
a descriptor memo, not unit recipes; its source suffix list also excluded
Python. This was one tree scan per Source invocation, not per function.
That memo is removed. Each tool descriptor now reads Ninja's actual
compilation dependencies and flags; the transparent ccache launcher is omitted.
Existing tests exercise unrelated Python/C++ edits, a header comment, a real
used-header edit, and one batch build that publishes two targets.

memo.json records two actual rung 1 units before and after unrelated reporting
Python edits (light jobs 103/106). The initial replay reused both LLVM prefixes
and emitted two backend objects; both matched the retained baseline. After the
Python edits, both complete unit results were reused, with zero LLVM or backend
commands and zero object/record differences. compilation-metrics.json reports
1.690 seconds; the broader cache elapsed time, including identity setup, is
18.141 seconds. This is a two-unit dependency proof, not a whole-image timing.
