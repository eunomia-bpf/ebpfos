# Preserve per-function native inputs at guest refresh

Raw host controls and both source versions: `results/wk-20261014T114931Z/guest-refresh-boundary-args/`; [key CSV](wk-native-boundary-refresh-20261014.csv).

The existing completed-run guest refresh forwards only `native_set`; it drops a queued `native_preparation_set`, `native_boundary_data` and `native_support`. A host control on the old function records one missing-option error; the repaired function forwards all four explicit new-image inputs and passes. This is a reproduced handoff gap, not an observed new compiler/KVM failure. The earlier [whole-image boundary repair](wk-whole-native-boundary-20261014/analysis.md) established why global marking and root-specific marking must remain separate.

The change forwards only the queued request's paths, preserving root-specific native marking and actual compiled eBPF support. It inherits no old-image boundary. Existing completed full-run audit, image/configuration checks, worker counts and fresh descriptor preparation remain unchanged. Thirteen transition and two per-function native controls pass; no compiler or KVM calls occur. No placeholder, verifier change or budget change is added.

Both active controllers retain their frozen inputs. No refresh request is issued by this repair. After scoped result publication, a following-image request can carry its matching declaration data, baseline preparation list and reverified support through the sole watcher's completed full-run boundary. That future result remains unmeasured; no admission or closure delta is claimed.
