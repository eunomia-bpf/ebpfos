# Stop load preparation at known missing emitted callees

Raw host diagnostics: `results/wk-20261013T025513Z/dependency-screen-controls.log.gz`,
`dependency-screen-controls-final.log.gz`, `dependency-screen-object-readback.json.gz`,
and the six `dependency-screen-*.py.gz` source snapshots. The adjacent
[CSV](wk-load-dependencies-20261013.csv) extracts their small key data.

WK now stops preparation for a compiled pending unit when the emitted-call
reader identifies an unresolved direct call to a known uncompiled eBPF body.
It records `dependency not compiled`, with an unchecked own body and no
verifier attempt. It emits no placeholder and changes no compiler, object,
guest, prototype, verifier rule or limit. Named checks in other real loads
still supply their normal own-body admission or rejection; missing dependencies
continue to block closure.

The reader also reports hardware exception-entry obligations, which can block
closure after a body admits. Objects containing `.ebpfos.exceptions` retain
the existing preparation path. So do objects with `.ksyms` imports, known
native edges/declarations, compiled callees and targets absent from the
compilation inventory. These conservative exclusions reduce coverage; this
check does not turn all source-closure blockers into skipped loads.

The final 149 host controls pass, including a real Clang 18 BPF ELF and its
unresolved call relocation, checkpoint CSV publication, and later named-body
evidence overriding the unchecked state. The first run had six assertion
errors because its fixture indexed the closure result as a tuple rather than
using the returned set; its compressed failure is retained. The active run's
`native_write_cr0` unit emits 14 instructions and contains an exception section;
the retained observer checks its actual object SHA and markers without copying
the object or running a guest.

The sole full run keeps compiler recipe `80d5401cc09f`, guest image
`11d33b167c3e`, four CPUs, 4096 MiB and unchanged verifier limits. This helper
is used at its compilation-to-preparation boundary; no restart or image swap
is requested. At the completed compilation boundary, `load-dependency-refusals.json.gz`
records 1,752 preparation refusals: 1,672 original functions and 80 auxiliaries.
`dependency-screen-cohort-readback.json.gz` retains that original-name split.
These are host decisions with unchecked bodies, not verifier rejections or
closure gains. KVM verdict delta and runtime saving remain pending. Completed headlines remain 18,314 compiled / 3,243 own-body
admitted / 2,905 closure-complete, and BusyBox 55/1,012.
