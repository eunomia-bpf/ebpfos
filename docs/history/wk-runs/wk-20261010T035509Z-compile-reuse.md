# Unchanged compilation cache restore

Raw: `results/wk-20261010T035509Z/warm-compile-reuse/`. [CSV extract](wk-20261010T035509Z-compile-reuse.csv).

This host control restores the active batch's exact frozen compilation inputs and compiler artifacts. It runs the ordinary extraction and per-stage content-addressed cache workflow over all 21,322 original/auxiliary entries with sixteen workers. It references the active prepared IR and compiler binaries; canonical assets are neither copied nor changed. Any compiler invocation is replaced by a failing callback, so a cache miss stops this control instead of recomputing or warming the changed-plugin variant.

The completed restore and row comparison took **579.305 seconds (9.66 minutes)**. All 21,322 rows matched the frozen function name, compilation result, terminal compiler stage/message, instruction count and input IR hash. The restored outcomes comprise 13,875 compiled originals, 226 compiled auxiliaries and 7,221 nonemitting outcomes; 14,414 backend records (including cached failures) were reused. Extraction and every executed lowering stage were reused; zero compiler invocations and zero KVM invocations occurred. The CSV retains every stage operation count. The timer includes the ordinary cache-output restoration, gzip/row writing, symbol inspection, internal cache snapshot and final row comparison. It excludes earlier canonical identity reads/preflight, later table publication and cleanup.

This measures unchanged compilation reuse on a host concurrently running full load preparation. It does not measure a changed-plugin rerun, stock own-body admission, closure-complete or an end-to-end single-rule latency. The fresh one-plugin comparison remains queued after the full baseline; its replacement plugin and outputs were not compiled or warmed by this control.

The first preflight accidentally passed `limit=None`; the actual batch CLI uses `limit=0`. These select the same unbounded inventory in Python but produce different cache-recipe hashes. The second preflight encountered the directory left by that first attempt. Both failed before the measured restore phase, and neither executed a compiler or KVM. `preflight-failures.json.gz` and `control.initial.py.gz` retain those attempts; the corrected control uses the actual recorded option and its own existing directory.

Generated control objects and intermediate units remain until this analysis and CSV are pushed. Compressed compiler diagnostics, rows, per-function table and executed script are retained with the calculation.
