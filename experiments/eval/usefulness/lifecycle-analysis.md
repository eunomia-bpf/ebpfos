# A faster memory policy needs state recovery after rollback

The agent's already verified/live-switched `is_mergeable_anon_vma` revision
still has its earlier [59.7–61.2% protection-loop benefit](budget-analysis.md).
This follow-up finds a remaining functional limit: its local headroom check
cannot repair VMAs retained before the mapping limit changes. Two independent
native/compiled KVM pairs reproduce the same lifecycle below. Raw:
`results/ev-eval-20261016-08/lifecycle/`.
[All 24 process-state observations](lifecycle-states.csv),
[host preparation](lifecycle-preparation.csv).

| Phase in the surviving process | Native arena VMAs / allocation errno | Revised-policy process |
|---|---|---|
| Warm eight guarded, populated regions | 17 / no probe | 33 / no probe |
| Lower guest mapping limit to 37 | 17 / 0 | 33 / ENOMEM (12) |
| Restore original code entry after failure | 17 / 0 | 33 / ENOMEM (12) |
| Ordinary protection calls merge regions, same limit | 17 / 0 | 17 / 0 |
| Restore original mapping limit, then unmap | 0 remaining | 0 remaining |

Both processes start with 29 total VMAs. The revised policy retains 45 after
warming; native retains 29. The controlled limit is initial count plus eight,
the same value (37) in every guest. This changes only the guest Linux mapping
limit, never a verifier budget or host setting. After an actual allocation
error, the controller requests runtime rollback and checks restored native
entry bytes. The worker stays alive with its existing address space. Code
restoration leaves 45 total VMAs and cannot make the allocation succeed.

Recovery uses the original kernel through ordinary mprotect calls: make each
whole three-page region read-only, then writable. This merges the retained
segments, reduces the total to 29 and permits allocation under the unchanged
limit. The two compiled repair-and-check phases take 80.4/51.6 µs, including
protection calls, an allocation probe, data checks and /proc/maps reading;
these are not pure syscall timings. All 24 tested sentinel bytes per process
survive every observation. Finally,
every arena unmaps and the original 65,530 limit is restored.

[The C workload](memory_lifecycle.c) communicates through pipes so code changes
occur between observations without restarting the application. It uses no
private kernel caller. Runtime rollback is triggered by observed failure,
not by verifier refusal; the candidate is memory-safe under the current
verifier and has already passed its earlier static-limit cases. This is an
application-specific recovery procedure over known mappings, not a general
runtime inverse or automatic defragmenter. It preserves these test values,
not every possible memory layout, concurrent access or resource history.

The usefulness target remains ordinary memory code without an extension hook;
no scheduler policy is changed. No policy/compiler/verifier change is made in
this follow-up. Native changed-policy compilation, broader application benefit
and general state recovery remain open. The narrow benefit is retained with
its functional and resource costs; verifier acceptance alone does not establish
a useful replacement. Ordinary guests remain partial native Linux on the
inherited 2,048-subprogram-cap image.
