# A numbered failure reason was filtered as an instruction trace

A verifier log contains both numbered instruction encodings and numbered failure text. Excluding every line beginning with a number can keep the load verdict while deleting its actual cause, making a compact historical extract misleading.

## What happened

On 2026-10-10 [1afb136f](https://github.com/eunomia-bpf/ebpfos/commit/1afb136f) corrected the result reader after a retained-console spot check found two missing diagnostics. In `results/r-byval-scalar-20261004.tar.gz`, member `r-byval-scalar-20261004/twentyfive/console.log`, lines 906–907 report `31: <invalid BPF map reference>` and that `.data..ro_after` was referenced but not created. The earlier extract retained the failed load but omitted those reasons. The [analysis](../history/data/r-byval-scalar-20261004.tar.gz.md) and [two-row diagnostics CSV](../history/data/r-byval-scalar-20261004.tar.gz.diagnostics.csv) record their recovery before cleanup.

The correction recognizes a numbered instruction's hexadecimal opcode form rather than every numeric prefix, adds known failure phrases and preserves diagnostics supplements on refresh. Retained old records were selected for rereading. These are data extraction and source controls, not a new KVM run. The underlying October 4 attempts used a Linux 7.1.8+ #4/Clang 18.1.3 native/eBPF coexistence image, now retired; the archive's name does not establish a by-value argument failure.

## Root cause

The filter treated a log display prefix as an instruction classification. Both the byte-level early filter and decoded-line filter excluded arbitrary numbered text; the actual missing lines and corrective diff establish the defect. It concealed a missing-map diagnosis, not a new verifier semantic issue.

## Options and trade-offs

Keeping every trace line preserves details but had already produced oversized extracts and obscured key data. Filtering all numbers is cheap but loses the observed failure. Recognizing instruction syntax and retaining failure reasons costs small parser/reread effort while leaving full supporting traces in compressed raw storage. Recovering from a still-retained archive preserves source coordinates; inferring a reason from the experiment name is unsupported. All choices leave Linux semantics, stock acceptance and runtime performance unchanged. Accurate bounded failure attribution fits [Design Measurement](../../docs/design.md); historical coexistence success supplies no current compiled-kernel credit.

## Decision and rule location

[The result reader](../../scripts/results-records.py) owns extraction and [the batch reader](../../scripts/result-record-batches.py) refreshes retained records. [AGENTS.md Execution evidence](../../AGENTS.md) owns small key data and publication before raw deletion. No product gate or duplicate provenance rule is added.

## Notice it early

Pair an encoded instruction line with numbered plain-language rejection text in a reader control. Join the extract's reason back to its exact raw member/line before cleanup; check that verdict and cause are both present. Record unreadable or removed raw as unavailable rather than claiming it was reread.

## Related lessons

[Register traces versus key data](verifier-register-traces-versus-key-data.md), [outcome columns](result-outcome-column-selection.md), [bounded previews](bounded-log-previews.md), [failure attribution](first-emitted-failure-attribution.md).

A second selection defect in the same retained-data review dropped Python exception class names during CSV reduction. A standalone `error` keyword does not match `FileNotFoundError` or `CalledProcessError`. Comparing the earlier saved extracts at `1ffe4976` recovered twelve observations across six runs; [807a0ad0](https://github.com/eunomia-bpf/ebpfos/commit/807a0ad0) published adjacent exception supplements and analysis notes. The [K record](../history/data/K-2026-10-01.tar.gz.md) retains the missing `target_successor_runtime.py` failure; the [M2 x86 record](../history/data/m2-x86-20261001.tar.gz.md) retains three `llc` SIGABRT failures. These are saved observations recovered from committed CSVs, not a raw reread or a successful experiment. The reader now retains exception class suffixes explicitly, and rereads preserve the supplements. Both defects concern actual failure-text syntax: reducing traces must preserve the observed reason, rather than relying on a verdict token or experiment name.
