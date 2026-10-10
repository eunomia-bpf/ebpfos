# LLVM's stack diagnostic also fires at the valid 512-byte boundary

Seventeen WK stack-diagnostic candidates produced fourteen frames above 512
bytes and three exactly 512. Ordinary LLVM 18 rejects a tiny 512-byte fixture,
while unchanged stock KVM accepts its visible −512 access and rejects −520 and
−1,024. Evidence: `results/proto-stack-frames-20261010/` metadata and KVM logs.
LLVM's emission-only `-bpf-stack-size=65536` exposed sizes for diagnostics; it
did not raise verifier budgets or admit oversized code. Count actual frame
sizes separately from backend diagnostics; earlier compiler failures leave the
whole-image count unknown. No product lowering or data placement was changed.
