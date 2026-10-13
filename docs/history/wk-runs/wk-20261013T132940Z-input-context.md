# Same-image rerun, changed loader context

The active `132940Z` rerun retains the completed `084455Z` run's canonical
inputs, descriptor BTF, native preparation and image `533673dfcfd0`. Seven
recorded artifacts changed: `types.so`, `loader`, `loop-counts.so`, `bindings.so`,
`arg-packets.so`, `units` and `driver`. This is a changed compiler/loader context,
not an isolated compiler rule. [CSV](wk-20261013T132940Z-input-context.csv).

Content-keyed load caching is active. Its identity includes the complete
object, image, BTF, loader and relevant authority/guest protocol; the legacy
lookup paths also retain the loader identity. The new loader hash therefore
expects **zero reused verdicts from the prior 17,250 loads**, even if an object
is byte-identical. Actual cache hits and misses will be measured after current
object preparation. The readback hashes the current saved loader and compares
the two recorded identities, with zero new compiler/KVM calls.

Current compilation, own-body admission, closure and BusyBox counts remain
pending. The last audited counts stay in STATUS. Raw readback, script and
runner/cache source: `results/wk-20261013T132940Z/input-context/`; the source
identities and preceding audit are in `results/wk-20261013T132940Z/identity.json.gz`
and `results/wk-20261013T084455Z/{identity,whole-run-audit}.json.gz`. The committed
CSV is an ordinary PVC file under 1 MB. No canonical IR, BTF or image is copied;
the unchanged batch continues and raw remains through publication.
