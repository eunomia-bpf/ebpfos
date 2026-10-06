# Byte per-CPU writes in the BusyBox set

The machine pass now lowers an exact `movb $1, %gs:$0` write when its
per-CPU base comes from a pointer load. It uses the same typed current-CPU
helper (154) as the existing read path, then emits the source byte store.
The stock verifier must prove that the loaded pointer is per-CPU memory;
the lowering does not turn an integer address into a trusted pointer.
Byte writes to named globals still use helper 154; the 64-bit write rule is
unchanged.

The latest complete matching-image control is S's 993-function
`results/s-busybox-pointer-fields-20261003/candidate-shared/coverage.tsv`:
**221 BPF objects, 63 stock-verifier admissions**. R's typed-entry retry
adds three distinct admissions, for a union of **221 compiled / 66
admitted**. An exhaustive scan of that control's retained per-unit
`forms.tsv` finds this byte-write form in exactly three preflight-cleared
units: `lru_activate`, `lru_add`, and `__mod_zone_page_state`. All three
previously stopped at LLVM codegen. The 724 x86-preflight-stopped units and
the 90 typed-entry retries are unaffected by this rule.

All three affected source closures were recompiled with the single new
machine rule and loaded in a real four-vCPU KVM guest on the same image.
They emit BPF, but none passes the stock verifier: the two `lru_*` units
first lack BTF for the native tracepoint static call, while
`__mod_zone_page_state` reaches helper 154 with a scalar loaded from the
synthetic input map. Thus the measured change is **+3 compiled / +0
admitted**. Combining only these changed rows with the saved complete set
gives **224/993 compiled, 66/993 admitted** including R's typed-entry
admissions. This is a differential count, not a fresh complete-set guest
rerun. No compiled source body ran in place of native BusyBox calls.

Raw candidate coverage and full guest log:
`results/r-percpu-write8-20261003/candidate/`. The guest records four CPUs,
`F_GUEST_END`, QEMU exit 0, Linux 7.1.8's unchanged stock verifier, and
matching bzImage SHA-256
`1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
The linked IR and image were reused; no kernel build or image copy was made.
Clang/LLVM is Ubuntu 18.1.3. Intermediate IR and the guest initramfs stayed
outside `results/` and are disposable. Synthetic-entry admission and arena
isolation do not establish live replacement or verifier success.
