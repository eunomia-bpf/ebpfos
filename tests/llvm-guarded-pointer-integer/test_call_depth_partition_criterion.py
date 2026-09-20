#!/usr/bin/env python3
"""The criterion for keeping an effectful call while fitting BPF's 8 frames.

BPF gives the verifier eight call frames (`UPSTREAM_MAX_CALL_FRAMES = 8`, so 7
retained edges deep). The producer fits the successor call graph by keeping a
forest -- 570 roots of 1375 components in the coherent `a760` request,
`upstream_call_depth_max = 7` -- and a call site that is not kept becomes a
helper call to `bpf_ktime_get_ns`, which sets r0 and touches no memory
(`077c9de`). That substitution keeps the shape of a call and loses everything
the callee did, including writes through caller-supplied pointers. It is what
leaves `nd->path.mnt` a known zero at verifier instruction 717:
`path_init -> nd_jump_root -> set_root` are cut, `set_root`'s write to
`nd->root` never runs, and the caller reads back the slot's previous value.

**The criterion.** A call may be replaced by a stub iff the callee has no
observable effect. The call's *return value* being unused is not that
condition: a callee can write through a pointer argument and return a status
nobody checks. This file measures the two questions separately:

* an *observable* effect is a store through a base that is not the callee's own
  frame pointer. A store to the callee's own `fp-N` slot is local and must not
  be counted -- `mas_prev` and `mas_next_range` each contain exactly one such
  store and no observable write at all, which is why the naive "the callee body
  holds a store" test is wrong;
* *result liveness* is the caller-side question `bpf_register_result_is_unused`
  answers.

**What this pins about the producer as it stands** (`307f52b`, `697a7d6`):
`bpf_register_result_is_unused` narrows the pointer-model candidate set, so a
pointer-returning site whose result is unused now keeps its real body instead
of the identity-bound pointer model. On the retained request that flip set is
26 sites; every one of their callees is load-only (mostly the generated
runtime pointer load), so the edit does not itself drop an observable effect
there, and the frame arithmetic stays within the limit (the deepest is
`pcpu_alloc_noprof` at owner frame 6 with a depth-0 callee, i.e. exactly 7).
Both of those are properties of *this* request's callee set, not of the
predicate: the predicate never reads the callee, so it cannot be the guard that
keeps effects.

Everything below is recomputable from the retained program and manifest.
"""
import json
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/component-gen'))
import target_upstream_jit_request as req  # noqa: E402

BUILD = ROOT / '.build'
REQUEST = BUILD / 'tujr-return-effects-snapshot-a760'
SYMBOLS = BUILD / 'selfhost-successor-load-image-snapshot-a760' / 'load-symbols.ndjson'
SIDECAR = BUILD / 'selfhost-successor-load-image-snapshot-a760' / 'llvm-pointer-provenance.json'

BPF_JMP_CALL = 0x85
BPF_PSEUDO_CALL = 1
BPF_EXIT = 0x95
BPF_LDX_DW = 0x79
BPF_STX_DW = 0x7b
BPF_MOV64_IMM = 0xb7
BPF_REG_FP = 10
MAX_FRAME = 7


def insn(code, regs, off=0, imm=0):
    return struct.pack('<BBhi', code, regs, off, imm)


def regs_byte(src, dst):
    return (src << 4) | dst


def call_pseudo(off):
    return insn(BPF_JMP_CALL, regs_byte(BPF_PSEUDO_CALL, 0), 0, off)


def exit_():
    return insn(BPF_EXIT, 0)


def ldx_dw(dst, src, off):
    return insn(BPF_LDX_DW, regs_byte(src, dst), off)


def stx_dw(src, dst, off):
    return insn(BPF_STX_DW, regs_byte(src, dst), off)


def mov_imm(dst, imm):
    return insn(BPF_MOV64_IMM, regs_byte(0, dst), 0, imm)


def owner_of(code):
    return {"arena_offset": 0, "bytes": len(code)}


def has_observable_store(body):
    """A store whose base is not the frame pointer: a write through something
    the callee was handed.  Stores to `fp-N` are the callee's own locals."""
    for index in range(len(body) // 8):
        opcode, regs, _, _ = struct.unpack_from('<BBhi', body, index * 8)
        if opcode & 0x07 in (2, 3) and (regs & 0xf) != BPF_REG_FP:
            return True
    return False


class TheCriterionTest(unittest.TestCase):
    def test_an_unread_result_is_not_a_reason_to_replace_a_call(self):
        # r0 is provably killed, and the callee writes through its argument.
        # The two questions have different answers; only the second may gate
        # replacing the call.
        caller = call_pseudo(1) + mov_imm(0, 0) + exit_()
        callee = ldx_dw(3, 1, 0) + stx_dw(3, 1, 8) + exit_()
        self.assertTrue(
            req.bpf_register_result_is_unused(caller, owner_of(caller), 0),
            "the result is genuinely unused in this fixture")
        self.assertTrue(has_observable_store(callee),
                        "the callee writes through its pointer argument")

    def test_a_store_to_the_callees_own_frame_is_not_an_effect(self):
        # The trap that makes a naive "does the callee store" test wrong:
        # mas_prev and mas_next_range each spill to their own fp-8 and nothing
        # else.  A stub is equivalent for a callee like that.
        callee = ldx_dw(1, 1, 0) + stx_dw(1, BPF_REG_FP, -8) + exit_()
        self.assertFalse(has_observable_store(callee))

    def test_a_pure_callee_is_the_case_a_stub_is_equivalent_for(self):
        callee = ldx_dw(1, 1, 0) + mov_imm(0, 0) + exit_()
        self.assertFalse(has_observable_store(callee))

    def test_result_liveness_is_sound_as_a_liveness_question(self):
        # The predicate answers its own question correctly; it is simply not
        # the effect question.  Pinned so a later change cannot quietly make it
        # wrong instead of replacing it.
        live = call_pseudo(1) + ldx_dw(1, 0, 0) + mov_imm(0, 0) + exit_()
        dead = call_pseudo(1) + mov_imm(0, 0) + exit_()
        returned = call_pseudo(1) + exit_()
        self.assertFalse(req.bpf_register_result_is_unused(
            live, owner_of(live), 0))
        self.assertTrue(req.bpf_register_result_is_unused(
            dead, owner_of(dead), 0))
        self.assertFalse(req.bpf_register_result_is_unused(
            returned, owner_of(returned), 0))


class RetainedRequestTest(unittest.TestCase):
    def setUp(self):
        manifest = REQUEST / 'upstream-jit-request.manifest.json'
        program = REQUEST / 'program.bpf.bin'
        if not manifest.is_file() or not program.is_file():
            self.skipTest('the retained a760 request is not present')
        self.root = json.loads(manifest.read_text())['root']
        self.program = program.read_bytes()
        self.layout = {entry['component_identity']: entry
                       for entry in self.root['component_layout']}
        self.names = {}
        if SYMBOLS.is_file():
            for line in SYMBOLS.read_text().splitlines():
                record = json.loads(line)
                self.names[record.get('id')] = record.get('name')

    def records(self, kind):
        return [record for record in self.root['compiler_call_relocations']
                if record.get('binding_kind') == kind]

    def packed_owner_of(self, site):
        for entry in self.root['component_layout']:
            if entry['body_instruction'] <= site < (
                    entry['body_instruction'] + entry['packed_instructions']):
                return entry
        return None

    def component_body(self, identity):
        entry = self.layout.get(identity)
        if entry is None:
            return None
        start = entry['body_instruction'] * 8
        return self.program[start:start + entry['packed_instructions'] * 8]

    def callee_has_observable_store(self, identity):
        body = self.component_body(identity)
        return None if body is None else has_observable_store(body)

    def result_is_unused(self, record):
        entry = self.packed_owner_of(record['instruction'])
        if entry is None:
            return None
        owner = {'arena_offset': entry['body_instruction'] * 8,
                 'bytes': entry['packed_instructions'] * 8}
        try:
            return req.bpf_register_result_is_unused(
                self.program, owner, record['instruction'] * 8)
        except req.RequestError:
            return None

    def test_a_cut_call_is_never_restored_at_publication(self):
        # A call replaced by the ktime stub carries no publication obligation,
        # so nothing later puts the callee's effect back.  Pointer-result sites,
        # by contrast, all carry one.
        plain = self.records('generated-component-call-relocation')
        self.assertTrue(plain, 'the request should contain cut call sites')
        for record in plain:
            self.assertEqual(
                [key for key in record if key.startswith('publication_requires')],
                [], 'a restored call would carry an obligation')
        pointer_result = self.records(
            'generated-pointer-result-component-call-relocation')
        self.assertTrue(pointer_result)
        self.assertTrue(all(record.get('publication_requires_'
                                       'identity_bound_native_call') is True
                            for record in pointer_result),
                        'pointer-result sites are restored at publication')

    def test_most_cut_sites_point_at_callees_that_write_observably(self):
        # The scale of the loss, and why result liveness cannot stand in for
        # it.  "Observable" excludes a store to the callee's own frame.
        plain = self.records('generated-component-call-relocation')
        with_effect = [record for record in plain
                       if self.callee_has_observable_store(
                           record['target_component_identity'])]
        self.assertGreater(len(with_effect) * 2, len(plain),
                           'the majority of cut sites write through a pointer')

    def test_the_717_chain_is_cut_at_real_named_sites(self):
        # The exact instance from 077c9de, on the live request: both links are
        # forest roots, the calls into them are cut with no obligation, and
        # both callees write observably, so their effect is what is lost.
        roots = set(self.root['upstream_call_forest_roots'])
        plain = self.records('generated-component-call-relocation')
        by_name = {name: identity for identity, name in self.names.items()}
        if 'set_root' not in by_name:
            self.skipTest('the retained symbol table is not present')
        for name in ('nd_jump_root', 'set_root'):
            identity = by_name[name]
            self.assertIn(identity, roots, f'{name} should be a forest root')
            sites = [record for record in plain
                     if record['target_component_identity'] == identity]
            self.assertTrue(sites, f'{name} should be cut at a real call site')
            for record in sites:
                self.assertEqual(
                    [key for key in record
                     if key.startswith('publication_requires')], [],
                    f'the cut call into {name} is never restored')
            self.assertTrue(self.callee_has_observable_store(identity),
                            f'{name} writes through a pointer')

    def certified_names(self):
        if not SIDECAR.is_file():
            return None
        payload = json.loads(SIDECAR.read_text())
        return {record['function']
                for record in payload['arena_owned_pointer_returns']
                if record.get('arena_owned') is True}

    def test_the_result_liveness_gate_is_uncorrelated_with_effects(self):
        # The decisive property: a liveness verdict says nothing about whether
        # the callee writes.  On this request the predicate calls 37 sites
        # unused and 8 of those have a callee that writes observably
        # (xas_store, rwsem_down_*_slowpath), while 226 of the sites it calls
        # used also write.  So it cannot be the guard that protects an effect.
        sites = self.records('generated-pointer-result-component-call-relocation')
        if not sites:
            self.skipTest('the retained request carries no pointer-result sites')
        unused_effectful = []
        for record in sites:
            if self.result_is_unused(record) is not True:
                continue
            if self.callee_has_observable_store(
                    record['target_component_identity']):
                unused_effectful.append(record)
        self.assertTrue(
            unused_effectful,
            'the request should contain unused-result sites whose callee writes')
        names = {self.names.get(record['target_component_identity'])
                 for record in unused_effectful}
        names.discard(None)
        self.assertIn('xas_store', names)

    def test_the_certified_flip_set_is_load_only_on_this_request(self):
        # What the edit actually changes here: only sites whose callee is
        # certified arena-owned lose that certification and keep the real
        # body.  That set is 26 sites and every callee in it is load-only, so
        # this request does not drop an observable effect through this path:
        # a property of the callee set, not of the predicate.
        certified = self.certified_names()
        if certified is None:
            self.skipTest('the retained sidecar is not present')
        sites = self.records('generated-pointer-result-component-call-relocation')
        flipped = []
        for record in sites:
            if self.result_is_unused(record) is not True:
                continue
            if self.names.get(record['target_component_identity']) in certified:
                flipped.append(record)
        self.assertTrue(flipped, 'the request should exercise the flip')
        for record in flipped:
            self.assertFalse(
                self.callee_has_observable_store(
                    record['target_component_identity']),
                'a certified flip site with a writing callee would drop an '
                'effect through a liveness guard')

    def test_the_flip_set_fits_the_budget_with_one_near_miss(self):
        # Retaining a real body costs 1 + below(callee) frames where the
        # pointer model cost 1 (the stub pushes no frame beyond the call).
        # Scope: exactly the sites the edit flips, i.e. unused-result sites
        # whose callee is certified arena-owned.  On this request the deepest
        # needs 7 -- the limit -- so there is no headroom; the single site that
        # would need 8 (`down_write -> rwsem_down_write_slowpath`) is *not*
        # certified, so the edit does not flip it and its model still bounds
        # the frames.
        certified = self.certified_names()
        if certified is None:
            self.skipTest('the retained sidecar is not present')
        sites = self.records('generated-pointer-result-component-call-relocation')
        if not sites:
            self.skipTest('the retained request carries no pointer-result sites')
        depth = self.call_depths()
        deepest = 0
        near_miss = 0
        for record in sites:
            if self.result_is_unused(record) is not True:
                continue
            owner = self.packed_owner_of(record['instruction'])
            if owner is None:
                continue
            frame = depth['frame'].get(owner['component_identity'])
            if frame is None:
                continue
            need = frame + 1 + depth['below'].get(
                record['target_component_identity'], 0)
            if self.names.get(record['target_component_identity']) in certified:
                deepest = max(deepest, need)
            else:
                near_miss = max(near_miss, need)
        self.assertEqual(deepest, MAX_FRAME,
                         'the certified flip set should reach the limit')
        self.assertGreater(near_miss, MAX_FRAME,
                           'an uncertified unused-result site needs 8 frames, '
                           'which is why certification, not liveness, is what '
                           'keeps that site inside the budget')

    def call_depths(self):
        entry_of = {entry['body_instruction']: entry['component_identity']
                    for entry in self.root['component_layout']}
        successors = {identity: set() for identity in self.layout}
        predecessors = {identity: set() for identity in self.layout}
        for entry in self.root['component_layout']:
            owner = entry['component_identity']
            for index in range(
                    entry['body_instruction'],
                    entry['body_instruction'] + entry['packed_instructions']):
                opcode, regs, _, imm = struct.unpack_from(
                    '<BBhi', self.program, index * 8)
                if (opcode == BPF_JMP_CALL and regs >> 4 == BPF_PSEUDO_CALL
                        and imm != -1):
                    target = entry_of.get(index + 1 + imm)
                    if target is not None:
                        successors[owner].add(target)
                        predecessors[target].add(owner)
        root_id = self.root['root_component_identity']
        frame = {root_id: 0}
        pending = [root_id]
        while pending:
            node = pending.pop()
            for child in successors[node]:
                candidate = frame[node] + 1
                if frame.get(child, -1) < candidate:
                    frame[child] = candidate
                    pending.append(child)
        # `below` is the longest retained chain under a node.  Relax to a
        # fixpoint; the retained graph is a forest, so this converges in at
        # most `max_frame` passes and needs no global topological order.
        below: dict[str, int] = {node: 0 for node in self.layout}
        for _ in range(MAX_FRAME + 1):
            changed = False
            for node, children in successors.items():
                candidate = max(
                    (1 + below[child] for child in children), default=0)
                if candidate > below[node]:
                    below[node] = candidate
                    changed = True
            if not changed:
                break
        else:
            raise AssertionError('call-depth relaxation did not converge')
        return {'frame': frame, 'below': below}

if __name__ == '__main__':
    unittest.main()
