# Resumable publication of compatible BusyBox components

Run the product C runtime through the retained compiler and L1 verifier, then
execute the separate native and compiled four-vCPU KVM guests:

```sh
python3 archive/experiments/rt-component-runtime/native-entry/run.py \
  --busybox-stepped \
  --source-group results/rt-busybox-vma-20261014-04/source.bc.gz \
  --out results/rt-stepped-publication-new
python3 archive/experiments/rt-component-runtime/native-entry/extract_stepped.py \
  --run results/rt-stepped-publication-new --out /tmp/rt-stepped-tables
```

The component objects are the existing thirteen original entries in four
independent groups. This step changes the compiled registration runtime:
begin retains the prepared target list; each step publishes one entry and
waits for that entry's old calls; recovery reverses a retained partial prefix.
A token distinguishes aborted transactions from retries at the same group
epoch. One serialized cold owner keeps all program descriptors alive.

C++ only transports requests, drives BusyBox and checks observations. Tests
reuse request storage after begin, pause between entries for BusyBox work,
refuse stale steps/recovery and fail each possible eight-entry prefix. The
existing held-call, rollback, removal and native result differentials remain.
The synchronous API is retained and tested in the preceding four-component
mode. See [analysis and data](stepped-analysis.md).

Each entry update still waits synchronously inside L1. Re-entry between roots
does not bound an individual grace period or transfer an arbitrary sleeping
source frame. Temporary compatible versions across independent roots remain
allowed. Changed layouts, shared-policy changes and dependency cycles require
one closed update set and atomic publication; this interface does not supply
that protocol. The enlarged runtime journal is constructed fresh in these
runs; its own live layout migration is not tested.
