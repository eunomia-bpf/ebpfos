# Admission losses and next-image cache expectation

Audited `212637Z` → `025513Z`: 88 own-body losses and 47 gains give −41;
63 closure losses and 34 gains give −29. Compilation rises by 124.
[All 88 functions, new diagnostics and owners](wk-admission-losses-20261013.csv):
64 now stop at the BTF entry argument contract **before body checking**;
22 reject nullable BTF-pointer access and two reject nullable-pointer
arithmetic. Every closure loss is within those 88 functions. V owns triage
of these prototype/pointer causes. Compiler and verifier image both changed,
so the data does not identify one responsible commit or justify undoing a
verifier check. The two lost BusyBox closures are `irq_enter_rcu` and
`memalloc_apply_gfp_scope`, both nullable-pointer access rejections.

Raw saved-row comparison, exact diagnostics, reader and production cache
sources: `results/wk-20261013T081005Z/loss-attribution/`. The reader checks
20,965 unique matching originals and reproduces the audited 88/63 loss sets;
this is a host readback, with no new compilation or KVM invocation.

The content-keyed load cache is active: complete ELF content, image/BTF,
loader and limits/authority protocol enter its key. Expected reuse from the
previous 17,222-load cohort is **0** on next image `533673dfcfd0`, because
the completed cohort used `11d33b167c3e`. A host control changing only the
image changes the production key. It credits no synthetic object as a real
cache hit. The production cache reader also retrieves an actual successful
saved load's complete JSON/verifier/libbpf triplet (load 294, archive 1,
completed `025513Z`); its receipt key and compressed payloads remain in the
raw readback. This offline read is not a reused next-image verification.
Exact same-image object receipts remain eligible on subsequent
reruns; the next preparation has not produced objects for an actual lookup
count. [Cache key data](wk-load-cache-expectation-20261013.csv).

The next run currently stops before per-function compilation: indirect-call
discovery throws `std::out_of_range` (SC). Its raw bindings log and incomplete
analysis retain that abort; it contributes no new admission or closure.
