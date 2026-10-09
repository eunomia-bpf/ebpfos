# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Pair static-call key and callback reads by source object, including forwarded actual arguments | 0 credited; next full WK run pending | Not executed |

The whole-image comparison removes **95,790 cross-object iterator dependencies**
from **310 tracepoint bindings**. Each retains its own iterator, every recorded
probe candidate and update writer. All earlier unknown effects and prototypes
remain; key stores, copies, partial writes and atomic replacements retain their
possible callback domains. Fields, object effects, calls and the **20,122**
unassigned write effects are unchanged. All **374 static / 1,608 field sets**
remain open; lowering still reports **3,514 unresolved calls**.

Both compiler suites, source-effect coverage checks and canonical LLVM
verification pass. Previous analyses fail the pairing/forwarding controls;
the revised analysis passes them and the write controls. Shared-header product
validation is recorded with the raw results. No KVM execution is claimed.

WK 151459: **2,734 own-body / 2,537 closure-complete**; no SC admission
regressions. APIC read (**8,920 compiled closures blocked**) and the clock read
path (**8,915**) remain open and first in [the ranking](PRIORITY.md). WK 181325
predates this rule; its watcher must complete a subsequent full run before
acceptance.

Raw: `results/sc-paired-source-updates-20261009.tar.gz`: `comparison.json`,
`source-coverage.json`, source projections, before/after reports, compiler
sources, controls and build logs. Exploratory guards, forwarding failures and
corrected comparison assumptions are retained. Canonical IR/BTF/images remain
in place; the existing archived ELF is streamed in memory. The earlier producer
rule's evidence remains `results/sc-hub-binding-effects-20261009.tar.gz`.
