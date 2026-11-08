# A compiled original entry reached by BusyBox

Linux's `__x64_sys_rseq` is independently admitted in WK's open-boundary
BusyBox result (`112157Z`, original ID3894). RSEQ is disabled in this L1
configuration; the unchanged source ignores its register-frame argument and
returns `-ENOSYS`. This is the first RT test connecting an admitted original
to actual BusyBox calls, after the private file-reference layout step.

Compiled C runtime code loads the component with the stock attachment BTF ID
and expected context, creates its tracing link and removes that registration.
The component is one BPF object: an entry adapter directly calls the separately
compiled original subprogram. The original is independently checked. The
controller prepares ELF/BTF and observes results; it does not implement loading
or attachment in the compiled execution.

Linux's existing `fmod_ret` attachment continues into native code for a zero
return. This experiment checks **every original return is a nonzero signed
32-bit constant** before using that interface for this particular entry.
It is consequently unsuitable for general file operations, successful syscalls,
void entries or arbitrary callbacks. There is no native fallback branch in the
component. Native-body suppression follows from the checked return domain and
Linux's attachment semantics; a native-body instruction counter was unavailable
in this image and is not reported as a measurement.

Separate four-vCPU KVM guests match 192 explicit syscall cases and a BusyBox
copy/compare workload. The installed compiled component handles 129 entries:
64 explicit calls and 65 BusyBox startup calls. Removing its program descriptor
retains the live link; removing the link restores the native entry. Both guests
have zero failures. [Analysis](analysis.md), [27 checks](checks.csv),
[entry counts](phases.csv), [source results](cases.csv),
[load/link/remove observations](operations.csv), [loaded program](program.csv), [stateful regression](regression.csv).

This establishes loading and attachment for one **stateless** original entry.
It does not establish a two-version switch, whole-component quiescence,
stateful Linux object replacement, layout migration or the 80% target. The
previous private file/credential storage is not attached to live Linux objects.
No new KOperation, native route, verifier rule or whole-image batch is added.

```
python3 archive/experiments/rt-component-runtime/rseq-entry/run.py --out results/rt-rseq-NEW
python3 archive/experiments/rt-component-runtime/rseq-entry/extract.py \
  --run results/rt-rseq-NEW --out archive/experiments/rt-component-runtime/rseq-entry
```

The runner reads the selected prepared image in place, or accepts a compressed
`--source-group`. Its C/C++ code is product/runtime or test transport as stated
in each source; Python only orchestrates, tests and extracts reports. The
original input, frozen compiler tools, instructions, logs and outputs remain
compressed under the run directory. Canonical IR, BTF and images are not copied.

The subsequent [two-version switching step](switch-README.md) now completes
eight synchronous real-entry switches during BusyBox workloads, with held
callbacks, compiled publication journals and separate native KVM comparison.
Its [analysis and twelve CSVs](switch-analysis.md) keep stateless real-entry
switching separate from stateful groups, physical reclamation and layout work.

The [registration-inverse step](remove-README.md) now removes actual entry
registrations synchronously, retains descriptor cleanup state, and prevents
stale inverses from matching a later binding. Its [analysis and eighteen CSVs](remove-analysis.md)
retain the preceding-image refusal, eight held removals/rebindings, the
complete earlier switch replay and the real filesystem entry-policy frontier.
