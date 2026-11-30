Archived from archive/experiments/shared-state-methods; canonical location: archive/experiments/shared-state-methods.
The original entry and historical links remain compatibility aliases.

# Two component methods sharing one state map

This independent KVM feasibility probe asks whether two separately loaded
component methods can use one persistent state map at the same time. It does
not modify the compiler or kernel. Run:

```sh
sh archive/experiments/shared-state-methods/run-kvm.sh .build/kernel-x86_64 results/<new-run>
```

`provider.bpf.c` defines two syscall methods over the same ARRAY map. The
guest loads method A with `EBPFOS_BPF_F_COMPONENT`, attempts method B while A
remains loaded, then runs A and reads the state. A fresh map repeats the test
with two ordinary sleepable BPF programs as the control. This ARRAY map
isolates the L1 ownership rule; this probe does not directly test an arena.

Four-vCPU KVM result: `results/shared-state-methods-final-20261001/`.
The guest reports Linux `7.1.8-00167-ga9f8be595b78-dirty`, and the image,
config, BPF object and runner hashes are in `identity.txt`. Component A loads
and changes 10 to 11. Component B fails at BPF_PROG_LOAD with `EBUSY` (16).
The ordinary-program control loads both methods and changes 10 to 13. Raw
loader output is in `console.log`; `summary.txt` contains the result lines.

The direct failure is the current L1 map lease: a map records one component
program owner in `include/linux/bpf.h`, and `admission.c` requires exactly one
program user. This is a genuine obstacle for a multi-program component package
whose methods need the same state map. The kernel uses the same lease for
arena maps, but the arena-specific path needs its own experiment before making
an arena execution claim. This test does not seal or publish the programs and
does not transfer a live Linux object. It establishes a loadability issue,
not a component semantic result.
