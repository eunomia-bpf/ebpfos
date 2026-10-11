# Address-value ABI screen, 2026-10-11

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Numeric address PHI/select traversal: withheld | 0 claimed; zero new source matches in 40 current original ABI failures | Not run; no product change or fixture |

[Key CSV](ADDRESS-JOIN-ABI-20261011.csv). Raw `results/v-address-join-abi-20261011/`, compressed alongside as `.tar.gz`. WK `111520Z` supplies 59 ABI error rows; its source query finds 267 pointer formals and 11 existing numeric matches. The `115921Z` compiler checkpoint retains 40 original failures plus one generated auxiliary: 211 original pointer formals, seven existing matches, zero added matches. Compiler-only movements supply no admission or single-rule credit.

One scoped core body, `init_header`, retains three prepared address-value descriptors but loses all three numeric matches after BTF recovery tags its destination `arg:untrusted`; that destination fails the generic writable unowned-slot profile. Reusing the earlier descriptor without checking the current graph would bypass this distinction. The frozen WK stages reproduce the stack-argument codegen failure. No original was loaded or executed; canonical assets remained in place. The first query used a missing input path and returned 2; only corrected queries supply counts. Exact query binary/source/headers, 23 used compiler plugins, selected bitcode and logs are retained.

All four historical V repairs remain admitted in completed WK; `is_x86_event` still lacks checked pmu phase evidence. Earlier shipped rules await WK's containing full-run admission deltas.
