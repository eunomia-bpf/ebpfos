# Shared Source unit cache qualification

The candidate is opt-in through compile-source's --unit-source-root. Its
cache is /workspaces/store/source-units; production's default remains unchanged
while REPRO qualifies rung 1 A/B.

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

The 256-unit production/candidate byte comparison was submitted as queue job 6
(receipt key 13de1630463b9387a52ecdda54654fc2378e42ca06eb9a6b5fae0f0e5723d025).
That comparison and task 3 migration are separate from this two-unit proof.
Task 3's raw source.bc/program.o files have been removed; lowered.bc, logs and
prepared objects remain. Its original terminal cache receipt was absent from
both the job cache and the current /var/tmp cache when inspected. Migration must
recover the original records or reuse retained lowering IR; it must not silently
report those missing raw files as imported.

TOOLBUILD's retained replay report is also not a pass: 12/37 production tools
match and 25 differ. For abi.so, the same-size ELFs differ in build-id, relocation,
text, symbol and string sections, including symbol order. These differences still
need explanation and correction before claiming tool byte equality.
