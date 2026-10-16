# Ordinary-code reachability on the current image

The new cohort changes no source policy. Of its 44 non-scheduler entries,
32 execute during fixed windows. The ordinary memory entry used by
the earlier agent proposal, is_mergeable_anon_vma, has
992 native, 496 first-copy and
496 second-copy fixed-window calls.
[All non-scheduler entries, including zeros](catalog-cohort-ordinary.csv).
The table explicitly records policy benefit as `not_measured`. Reachability alone supplies no policy benefit. This run observes no policy
guard fields or source return decisions, so it does not establish that the
changed predicate would activate under BusyBox.

The existing agent-authored full-C-source proposal defers a populated shared
anonymous-VMA merge only for a single mm user, fewer than 128 mappings and
more than 16 remaining mapping slots. Its verified live-switch/application
benefit, locked/fork/thread zero-benefit cases, larger-pool regressions and
post-rollback state limits stay on their original image.
[Persistent-client benefit and limits](stream-analysis.md),
[corrected per-call costs](../overhead/exec-call-analysis.md).
Those numbers are not transferred to this catalog image. This step supplies
fresh coverage, overhead, switching and bounded safety evidence; porting and
remeasuring the changed memory body on this image was open in this run. The
later [memory experiment](catalog-memory-analysis.md) measures that body
separately on the same image; this cohort's table still describes unchanged code. No scheduler
policy or existing extension hook is used for usefulness.

Raw: `results/ev-eval-20261016-34/`, eight real KVM boots.
[Image/method](../overhead/catalog-cohort-analysis.md).
