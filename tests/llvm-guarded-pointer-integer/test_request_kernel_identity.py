#!/usr/bin/env python3
"""The gate must reject a request whose kfunc ids came from another kernel.

The KVM gate already refused a request whose recorded vmlinux sha differs
from the one being booted. That checks the *label*: it proves the request
says it was built against this kernel. It does not prove the ids inside it
came from this kernel, and those are two different things.

The 65ff request is the case that separates them. It records
`llvm_pointer_provenance_vmlinux_sha256 = sha256:65ff272b...`, which is
exactly the placement vmlinux, so the sha preflight passes it -- and it
still carries `bounded_memory_kop_btf_id = 23565`, which is the compiler
kernel's id and a FUNC_PROTO in the placement vmlinux. The load then dies
before instruction 0 with "kernel btf_id 23565 is not a function", after
spending a full boot.

So the gate also resolves every kfunc id the request carries against the
BTF of the vmlinux it is about to boot, using the in-tree checker. These
tests pin that the check is wired in and that it actually discriminates:
a request paired with the vmlinux it names passes, and the same request
paired with a different vmlinux is rejected. Neither depends on any
particular request being broken, so they stay meaningful once the producer
is corrected.
"""
from pathlib import Path
import hashlib
import json
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[2]
GATE = ROOT / 'scripts/run-upstream-jit-compiler-kvm.sh'
CHECKER = (ROOT /
           'tests/target-upstream-jit-request/upstream_repro_kfunc_btf_identity.py')
BUILD = ROOT / '.build'


def digest(path: Path) -> str:
    accumulator = hashlib.sha256()
    with path.open('rb') as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b''):
            accumulator.update(chunk)
    return 'sha256:' + accumulator.hexdigest()


def requests_with_claimed_vmlinux():
    """Every built request paired with the vmlinux image it names, if present."""
    if not BUILD.is_dir():
        return []
    vmlinux_by_digest = {}
    for candidate in sorted(BUILD.glob('kernel-x86_64-*/vmlinux')):
        vmlinux_by_digest.setdefault(digest(candidate), candidate)
    pairs = []
    for manifest in sorted(BUILD.glob('*/upstream-jit-request.manifest.json')):
        request = manifest.with_name('upstream-jit-request.bin')
        if not request.is_file():
            continue
        try:
            claimed = json.loads(manifest.read_text()).get('inputs', {}).get(
                'llvm_pointer_provenance_vmlinux_sha256')
        except (json.JSONDecodeError, OSError):
            continue
        vmlinux = vmlinux_by_digest.get(claimed)
        if vmlinux is not None:
            pairs.append((request, vmlinux, vmlinux_by_digest))
    return pairs


class RequestKernelIdentityTests(unittest.TestCase):
    def test_the_gate_resolves_the_ids_not_only_the_recorded_sha(self):
        # Wiring: matching the sha is necessary but does not imply the ids
        # resolve, so the gate has to run the id check too.
        gate = GATE.read_text()
        self.assertIn('llvm_pointer_provenance_vmlinux_sha256', gate)
        self.assertIn('upstream_repro_kfunc_btf_identity.py', gate)
        self.assertLess(gate.index('llvm_pointer_provenance_vmlinux_sha256'),
                        gate.index('upstream_repro_kfunc_btf_identity.py'),
                        'the cheap sha check should run first')

    def test_the_gate_refuses_rather_than_booting_when_ids_do_not_resolve(self):
        gate = GATE.read_text()
        section = gate.split('upstream_repro_kfunc_btf_identity.py', 1)[1]
        refusal = section.split('fi', 1)[0]
        self.assertIn('exit 1', refusal)
        # The refusal must precede the boot, or it has cost what it saves.
        self.assertLess(gate.index('upstream_repro_kfunc_btf_identity.py'),
                        gate.index('qemu-system-x86_64')
                        if 'qemu-system-x86_64' in gate else len(gate))

    def test_a_request_resolves_against_the_vmlinux_it_names(self):
        pairs = requests_with_claimed_vmlinux()
        if not pairs or not CHECKER.is_file():
            self.skipTest('no built request paired with its named vmlinux')
        checked = 0
        for request, vmlinux, _ in pairs:
            done = subprocess.run(
                ['python3', str(CHECKER), str(request), str(vmlinux)],
                capture_output=True, text=True)
            if done.returncode == 0:
                checked += 1
        self.assertTrue(
            checked,
            'no request resolved against the vmlinux it names; every built '
            'request is incoherent with its own kernel')

    def test_the_same_request_is_rejected_against_a_different_vmlinux(self):
        pairs = requests_with_claimed_vmlinux()
        if not pairs or not CHECKER.is_file():
            self.skipTest('no built request paired with its named vmlinux')
        for request, vmlinux, by_digest in pairs:
            others = [value for key, value in by_digest.items()
                      if value != vmlinux]
            if not others:
                continue
            good = subprocess.run(
                ['python3', str(CHECKER), str(request), str(vmlinux)],
                capture_output=True, text=True)
            if good.returncode != 0:
                continue      # this request is not the coherent one; try next
            bad = subprocess.run(
                ['python3', str(CHECKER), str(request), str(others[0])],
                capture_output=True, text=True)
            self.assertNotEqual(
                bad.returncode, 0,
                'the check passed a request against a kernel it was not '
                'packed against, so it does not discriminate')
            return
        self.skipTest('no coherent request and alternative vmlinux available')


if __name__ == '__main__':
    unittest.main()
