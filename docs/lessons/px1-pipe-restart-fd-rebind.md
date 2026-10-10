# A numeric descriptor can name a different object after syscall restart

[This native KVM prototype](../../experiments/proto/pipe-restart-fd-rebind/README.md)
held a read on an inherited ring or linear pipe-like object. The signal handler
used `SA_RESTART` and either left its reader fd alone or replaced it with the
opposite-layout reader using `dup2`. All 24 cases passed. In all 12 replacements,
the original object's interrupted attempt unwound, and the automatically
restarted read entered the replacement object's operations/wait queue. Controls
re-entered the old object. The syscall's numeric fd remained 4 in both policies.

The unselected object's distinct bytes and writer close did not complete the
reader during separate 30 ms observations. Selected data and writer close
returned matching bytes/EOF; every unselected payload remained intact for its
later drain. Handler dup2 took 1.430–2.740 us. All 48 objects were freed with no
wrong-layout accesses, and native module unload succeeded.

Linux retries the syscall instruction for this signal action, and `ksys_read`
looks up the numeric fd on each new entry. The handler changes the fd-table
slot before that lookup. A runtime which pins the original object across the
user handler and automatic retry would change Linux's data and EOF behavior.
Preserve the source's lookup boundary. This differs from an individual entered
kernel attempt, which uses its already-selected file/operations until it exits.

The parent retained reader references for inspection and draining; no object or
code was reclaimed during the handler. This bounded native device is not a
kernel-view runtime, actual code replacement, a full restart/pipe contract or
compiled eBPF test. The TSC diagnostic and summary split two console rows;
extraction joins only their recorded fragments and preserves compressed raw.

[Analysis, timing limitations and raw path](../../experiments/proto/pipe-restart-fd-rebind/analysis.md)
and [24-row CSV](../../experiments/proto/pipe-restart-fd-rebind/measurements.csv)
provide the evidence. Lane LS maintains the lesson index.
