# A changed server error string broke missing-index recovery

A client that recognizes recoverable states by exact error text can treat a newer server’s equivalent message as an unexpected fatal failure. A server with the required feature may still fail during initialization.

## What happened

The [indexed-search follow-up](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-01-redis-afs-indexed-search-workload-reproduction.md) records a Search-capable Redis 8.8.0 server whose missing index response was `SEARCH_INDEX_NOT_FOUND Index not found`. The cached Redis AFS matcher did not recognize that form, so initialization failed. A declared local compatibility patch classified it as missing-index state; the adapted 200-file workload then passed. Raw: `results/reproduction/2026-07-01-official-workloads/redis-afs-md-indexed-search/redis8-search-probe.log`, `indexed-small-run.log` and `summary.json`. This was external-source adaptation, not an upstream fix or new project execution.

## Root cause

The client’s text matcher represented a narrower protocol contract than the server version’s actual response. The report directly identifies the mismatch.

## Options and trade-offs

Pinning the known server reduces compatibility work but may omit a required feature. Adding the specific equivalent missing-index response restores intended recovery with a focused compatibility cost. Treating every error as missing-index would hide authentication, transport or real data failures. Structured status codes, when available, reduce text sensitivity. None changes stock verifier behavior or proves current kernel performance.

## Decision and rule location

The cached source patch and original error were disclosed, with indexed CLI claims still withheld. [AGENTS.md Safety invariant](../../AGENTS.md) owns honest failures; [design Measurement](../design.md) owns executed evidence scope.

## Notice it early

Retain the actual server version and full response. Verify that the recovery branch handles the observed state while unrelated errors remain failures; feature probing alone does not validate initialization.
