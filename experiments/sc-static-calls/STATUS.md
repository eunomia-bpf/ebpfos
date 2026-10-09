# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Pair static-call key and callback reads by source object, including forwarded arguments | 0 credited; next full WK run pending | Not executed |
| Follow defined return values to their actual source storage (deferred) | 0; no core write resolved or call set closed | Not executed |

The installed pairing rule removes **95,790 cross-object iterator dependencies**
across **310 tracepoint bindings**, retaining own iterators, probes, writers,
prototypes and unknown effects. All **374 static / 1,608 field sets** remain
open; **3,514 calls** remain unresolved.

The returned-storage candidate passes both compiler suites and matched
canonical LLVM verification. Whole-image effect coverage fails: **13 existing
write scopes are lost**, increasing unassigned writes **20,122 → 20,138**;
core effects and call target sets do not improve. **The candidate is not
installed.** Earlier positive controls fail; corrected return/overlay controls
pass. Initial SIGKILL runs and control setup errors are retained.

WK 151459: **2,734 own-body / 2,537 closure-complete**; no SC admission
regressions. APIC read (**8,920 compiled closures blocked**) and clock read
(**8,915**) remain first in [the ranking](PRIORITY.md). Subsequent full WK
acceptance and differential execution remain pending.

Raw: `results/sc-returned-write-domains-20261009.tar.gz`: `summary.json`,
`comparison.json`, lost scopes, before/after reports, frozen compiler sources
and compiler/control logs. Prior pairing evidence:
`results/sc-paired-source-updates-20261009.tar.gz`. Canonical inputs stay in
place; the original archived ELF is streamed in memory.
