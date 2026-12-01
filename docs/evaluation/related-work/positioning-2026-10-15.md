# Positioning scan, 2026-10-15

Asked by the operator: "先去查资料分析一下?". The scan is from a web search. Items marked "not verified" were not read in full.

## Compiling existing kernel code to eBPF or another safe IR

- No prior work compiles unmodified Linux C into verifier-accepted eBPF at scale.
- Closest prior work:
  - Single files and curated libraries compiled to BPF: lib/glob.c in the arena series (LWN 964641) and libarena (LWN 1078526).
  - Hand ports of subsystems: TCP congestion control via kfuncs (LWN 856005), BPF qdisc, and eTran (NSDI'25: TCP and Homa in eBPF).
  - Whole-kernel IR without a verifier: Linux on WebAssembly (LKML, Nov 2025).
  - Semi-automatic driver migration to a safe language: Decaf (ATC'09, drivers to Java).
- The field's current answers to the verifier gap:
  - Change the language or the checker: Rex (ATC'25, safe Rust), KFlex (SOSP'24, verifier for interface compliance; SFI and cancellation at run time), BeePL (verified compiler to eBPF).
  - Make the verifier accept more: BCF (SOSP'25), VEP (NSDI'25).
  - Critique: "Kernel extension verification is untenable" (HotOS'23).

## Replacing kernel code at run time

- Unverified native replacement: Ksplice, livepatch (per-task consistency, shadow variables), K42, DynAMOS (multiple live versions), Proteus/Ginseng, PROTEOS (state transfer and rollback), Mvedsua, WfPatch, KUP.
- Plugsched (ASPLOS'23) automatically extracts the scheduler subsystem from source and live-replaces it, with data migration and rollback. The replacement is native.
- Safe-language subsystems with live upgrade: Bento (FAST'21) and Enoki (EuroSys'24); clean-slate OSes Theseus and RedLeaf (OSDI'20).
- BPF today:
  - freplace replaces only BPF globals.
  - fmod_ret is limited to error-injection or kfunc-tagged functions.
  - 2026 RFCs and samples hand a livepatched function to BPF or struct_ops manually, one function at a time: Shao, LWN 1066123; Song Liu's sample; LPC'26 "replace set".
- Xkernel (OSDI'26) makes any performance constant tunable from eBPF without hand-made hooks, using a binary-analysis safety span.

## Automatic interfaces and contracts

- KSplit (OSDI'22) derives interface specifications for unmodified drivers from source: 2,476 generated lines with 53 manual changes for ixgbe.
- Also: LXFI, Nooks, BGI, LXDs, O2C (eBPF compartments) and Multiverse (compiler-generated variants).

## What this means for the whole-module target

- Looks new: an existing Linux module (a driver or a filesystem), compiled automatically and unmodified into verified eBPF, running in place of the native module and switchable at run time.
  - Prior work is either manual (eTran, qdisc, TCP congestion control, Decaf), native (Plugsched, livepatch), a different safe language (Rex, Bento, Enoki), or isolation without verification (KSplit, LXDs).
- Strongest risks:
  - **Escape-hatch critique.** The module calls the rest of the kernel through kfuncs checked only against prototypes. Novelty and safety then depend on deriving and enforcing the semantic contracts at the module boundary: locking, RCU, reference counts, ownership and execution context. KSplit and LXFI show that this, not the prototype, is the hard part.
  - **Compiler-inserted checks.** NULL checks and iteration budgets will be compared with KFlex's run-time checks. The claim must be "static verification plus compiler-inserted checks, never a weaker verifier".
  - **Verifier pass rate.** The rate must be high for the chosen module, not 15% of leaf functions.
