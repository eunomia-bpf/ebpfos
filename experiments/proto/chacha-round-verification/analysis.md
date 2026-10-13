# ChaCha: loop splitting admits; rotate outlining reduces proof work

[measurements.csv](measurements.csv) records the corrected five-form comparison.
Both uncut objects reach 1,000,001 processed instructions under the unchanged
million-instruction limit, despite only 588/593 function instruction slots.
The verifier failure is processing work, not a million-slot emitted object.
The same actual scalar body cut at its only back edge admits at 1,307
processed instructions; grouping sixteen steps admits at 1,370. Outlining
32 rotate sites into four global scalar bodies reduces the group's work to
1,073. Emitted slots grow 906→951, JIT bytes 3,998→4,484 and local stack
112→152 bytes. No execution-time conclusion follows.

`results/proto-chacha-rounds-20261013/` retains the one canonical selected
extraction, original IR, frozen sources and generic cut, first five objects,
compiler/stack/symbol logs, two KVM commands and serial streams, native oracle,
verifier logs and completed native/compiled cases. Its first step inherits
Linux's hidden visibility; the three returning forms admit and execute in
caller context, without a named independent step check. The group and rotate
helpers have their own checks. That result is excluded from the intended
independent-step headline, without calling it a verifier failure.

`results/proto-chacha-rounds-20261013-global/` retains the corrected snapshot,
objects, full named admitted-form checks, statistics-only uncut failures,
separate KVM runs and source-loop analysis. Only the generated clone's
external/default visibility changes. Every executable section is identical
between attempts; [code.csv](code.csv) and [symbols.csv](symbols.csv) retain
this direct comparison. Native oracle, every case/read/call stream and loaded
sizes are identical. [metadata.csv](metadata.csv) records one/sixteen proof
work 1,308/18,895→1,307/1,370 and outlined-group 13,668→1,073. The actual
checks establish the corrected independent step and both group boundaries.
All four rotate helpers also have named successes in the outlined group.

Both native guests execute 608 original, 608 outlined and 608 observation
calls. The corrected compiled guest compares 608 requests in each of three
admitted forms, all zero errors. The selected configured source IR has no
warning block or assembly; nothing is erased to accommodate diagnostics.
Usual 12/20 counts are separate from nonpositive/odd/large finite diagnostics;
no conclusion covers source counter overflow or unrestricted caller counts.
An independent model executes sequential quarter rounds and preserves all
other input words. [native.csv](native.csv) and [coverage.csv](coverage.csv)
record its agreement with all three native bodies.

All corrected comparisons preserve 46,080 ordered source accesses, including
23,040 final stores. The source keeps sixteen words in SSA through the loop.
All 37,248 pending returns preserve the initial input image and exactly the
sixteen initial reads; there is no intermediate write or repeated input load.
The 83-spill record is 712 bytes in every cut form. [source-edges.csv](source-edges.csv)
records the finite source-count expectation independently of compiled phase
counts; [boundaries.csv](boundaries.csv) and [cases.csv](cases.csv) match those
counts and all sentinel/done/invalid-phase checks. The exact edge, saved state
and resumption sequence are in the README for U.

The first report reader omits `.json` from the priority filename and fails
before any table is written. `extract-first.py.gz` and `extract-first.log.gz`
in corrected raw retain that diagnostic; the repaired extractor changes no
execution. `extraction-validation.log.gz` retains the successful raw readback.
All CSVs use LF, each below one megabyte. No build or guest fails; the inherited
unused generic-parser main produces a compiler warning preserved in the logs.
Expanded work and owned guests were removed; raw is compressed and retained.

This establishes admission and source equality under the bounded private
fixture contract. It does not establish the original caller's typed memory
or count authority, live object lifetime/context, state placement, replacement
or performance. No product rule, native registration, new KOperation or
whole-image batch runs. [priority.csv](priority.csv) records 845 overlapping
BusyBox paths from the last completed native-aware WK archive, not recovered
admissions. WK's next run remains incomplete. The next candidate is
`trace_probe_match_command_args`'s jump-limit failure, subject to re-ranking;
memory-copy work remains with V/P.
