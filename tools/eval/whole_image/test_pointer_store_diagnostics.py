"""Retained L1 diagnostics must survive named-body and completed-report parsing."""
import gzip
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch

import report
import run

FIELD_ERROR = 'pointer store: field authority missing for func#1 type=23361 off=142000 size=8'
RAW = ('Validating __wk_btf_73746f72655f74657374() func#1...\n'
       '48: (7b) *(u64 *)(r2 +0) = r1\n'+FIELD_ERROR+'\n'
       'processed 48 insns (limit 1000000) max_states_per_insn 0\n')


class PointerStoreDiagnostics(unittest.TestCase):
    def test_partial_pointer_store_is_distinct_from_field_authority(self):
        diagnostic = ('cannot access ptr member string_ptr with moff 3 in '
                      'struct acpi_resource_source with off 3 size 1')
        raw = ('Validating __wk_btf_73746f72655f74657374() func#1...\n'
               '193: (73) *(u8 *)(r2 +0) = r1\n'+diagnostic+'\n'
               'processed 194 insns (limit 1000000)\n')
        row = dict(id=0, function='store_test', compiled=True)
        run.apply_verdict(row, dict(rc=-13, errno=13, stage='load'), raw, '')
        self.assertEqual(row['own_body_verdict'], 'rejected')
        self.assertEqual(row['verifier_message'], diagnostic)
        self.assertEqual(row['verifier_instruction'], 193)
        self.assertEqual(row['verifier_class'], 'pointer_member_access')

    def test_pointer_member_reads_and_shifted_accesses_keep_one_family(self):
        for offset, width in [(8, 4), (11, 8)]:
            diagnostic = (f'cannot access ptr member stack_lock with moff 8 '
                          f'in struct state with off {offset} size {width}')
            raw = '9: (79) r1 = *(u64 *)(r2 +0)\n'+diagnostic+'\n'
            self.assertEqual(run.verifier_failure(raw), (diagnostic, 9))
            self.assertEqual(run.classify(diagnostic), 'pointer_member_access')

    def test_field_authority_is_explicit_not_a_silent_store(self):
        self.assertEqual(run.verifier_failure(RAW), (FIELD_ERROR, 48))
        self.assertEqual(run.classify(FIELD_ERROR), 'field_authority')
        row = dict(id=0, function='store_test', compiled=True)
        run.apply_verdict(row, dict(rc=-13, errno=13, stage='load'), RAW,
                          'libbpf: prog: BPF program load failed')
        self.assertEqual(row['own_body_verdict'], 'rejected')
        self.assertEqual(row['verifier_message'], FIELD_ERROR)
        self.assertEqual(row['verifier_class'], 'field_authority')
        self.assertEqual(report.owner(report.cause(row), []), 'U')

    def test_read_only_native_record_store_keeps_the_real_message(self):
        raw = '17: (7b) *(u64 *)(r1 +104) = r2\nonly read is supported\nprocessed 16 insns (limit 1000000)\n'
        self.assertEqual(run.verifier_failure(raw), ('only read is supported', 17))
        self.assertEqual(run.classify('only read is supported'), 'memory_write_authority')

    def test_non_global_replacement_target_retains_zero_instruction_failure(self):
        diagnostic = 'inode_just_drop() is not a global function'
        raw = diagnostic+'\nverification time 199 usec\nprocessed 0 insns (limit 1000000)\n'
        self.assertEqual(run.verifier_failure(raw), (diagnostic, None))
        self.assertEqual(run.classify(diagnostic), 'global_linkage')

    def test_static_and_context_replacement_refusals_are_distinct(self):
        for diagnostic, category in [
                ('Cannot replace static functions', 'global_linkage'),
                ('arg0 in gid_cmp() is not a pointer to context', 'program_context')]:
            raw = diagnostic+'\nprocessed 0 insns (limit 1000000)\n'
            self.assertEqual(run.verifier_failure(raw), (diagnostic, None))
            self.assertEqual(run.classify(diagnostic), category)

    def test_other_explicit_pointer_store_obligations_are_retained(self):
        diagnostic = 'pointer store: nullable value for nonnull field'
        text = RAW.replace(FIELD_ERROR, diagnostic)
        self.assertEqual(run.verifier_failure(text), (diagnostic, 48))

    def test_prior_field_error_does_not_replace_final_rejection(self):
        text = FIELD_ERROR+'\n'+RAW.replace(FIELD_ERROR, 'R1 !read_ok')
        self.assertEqual(run.verifier_failure(text), ('R1 !read_ok', 48))

    def test_native_record_argument_diagnostic_is_not_empty(self):
        for record, instruction in [('xarray', 17), ('ma_state', 42),
                                    ('vm_area_desc', 11), ('page', 44)]:
            diagnostic = (f'arg#0 pointer type STRUCT {record} must point to '
                          'scalar, or struct with scalar')
            raw = (f'Validating __wk_btf_73746f72655f74657374() func#1...\n'
                   f'{instruction}: (85) call native_record#123\n'
                   'max struct nesting depth exceeded\n'+diagnostic+'\n'
                   'processed 27 insns (limit 1000000) max_states_per_insn 0\n')
            self.assertEqual(run.verifier_failure(raw), (diagnostic, instruction))
            self.assertEqual(run.classify(diagnostic), 'btf_prototype')

    def test_modified_percpu_diagnostic_is_not_empty(self):
        diagnostic = 'dereference of modified percpu_ptr_ ptr R1 off=155840 disallowed'
        text = ('3: (85) call bpf_this_cpu_ptr#154\n'+diagnostic+'\n'
                'processed 3 insns (limit 1000000) max_states_per_insn 0\n')
        self.assertEqual(run.verifier_failure(text), (diagnostic, 3))
        self.assertEqual(run.classify(diagnostic), 'pointer_provenance')

    def test_optional_native_record_note_does_not_replace_later_stop(self):
        diagnostic = ('arg#0 pointer type STRUCT page must point to scalar, '
                      'or struct with scalar')
        self.assertEqual(run.verifier_failure(diagnostic+'\n'+RAW), (FIELD_ERROR, 48))

    def test_optional_static_type_tag_note_without_instruction_trace(self):
        note = 'arg#0 type tag is not supported in static functions'
        failure = 'The sequence of 8193 jumps is too complex.'
        statistics = ('verification time 4431317 usec\nstack depth 144+0\n'
                      'processed 322170 insns (limit 1000000) max_states_per_insn 4\n')
        self.assertEqual(run.verifier_failure(note+'\n'+failure+'\n'+statistics), (failure, None))
        self.assertEqual(run.classify(failure), 'verifier_limit')
        self.assertEqual(run.verifier_failure(note+'\n'+statistics), (note, None))
        self.assertEqual(run.classify(note), 'btf_prototype')

    def test_real_stop_before_optional_note_stays_first(self):
        failure = 'R1 !read_ok'
        note = 'arg#0 type tag is not supported in static functions'
        self.assertEqual(run.verifier_failure(failure+'\n'+note+'\n'), (failure, None))

    def check_misaligned_atomic(self, function, instruction, operation, size):
        diagnostic = f'misaligned access off (0x0; 0xffffffffffffffff)+0 size {size}'
        text = (f'Validating __wk_btf_{function.encode().hex()}() func#1...\n'
                f'{instruction}: {operation}\n{diagnostic}\n'
                'processed 15 insns (limit 1000000) max_states_per_insn 0\n')
        self.assertEqual(run.verifier_failure(text), (diagnostic, instruction))
        row = dict(id=0, function=function, compiled=True)
        run.apply_verdict(row, dict(rc=-13, errno=13, stage='load'), text,
                          'libbpf: prog: BPF program load failed')
        self.assertEqual(row['own_body_verdict'], 'rejected')
        self.assertEqual(row['verifier_instruction'], instruction)
        self.assertEqual(row['verifier_message'], diagnostic)
        self.assertEqual(row['verifier_class'], 'memory_alignment')
        self.assertEqual(report.owner(report.cause(row), []), 'V')

    def test_atomic_exchange_alignment_has_a_real_diagnostic(self):
        self.check_misaligned_atomic('bpf_kptr_xchg', 19,
            '(db) r0 = atomic64_xchg((u64 *)(r1 +0), r0)', 8)

    def test_atomic_fetch_add_alignment_has_a_real_diagnostic(self):
        self.check_misaligned_atomic('ebpfos_admission_binding_get', 12,
            '(c3) r0 = atomic_fetch_add((u32 *)(r1 +0), r0)', 4)

    def test_completed_report_refreshes_only_stateless_parser(self):
        marker = object()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); (root/'kvm').mkdir()
            triplet = {'0.json': json.dumps(dict(rc=-13, errno=13, stage='load')).encode(),
                       '0.verifier': RAW.encode(),
                       '0.libbpf': b'libbpf: prog: BPF program load failed'}
            with tarfile.open(root/'kvm/0.tar.gz', 'w:gz') as archive:
                for name, data in triplet.items():
                    member = tarfile.TarInfo(name); member.size = len(data)
                    archive.addfile(member, io.BytesIO(data))
            row = dict(id=0, function='store_test', compiled=True, verification='ready')
            with patch.object(run, 'verifier_failure', return_value=(
                    'no terminating verifier diagnostic (last instruction: memory store)', 48)), \
                 patch.object(run, 'classify', return_value='no_diagnostic_store'), \
                 patch.object(run, 'CACHE', marker), patch.object(run, 'FROZEN_STAGES', marker):
                report.refresh_failure_diagnostics(root, [row])
                self.assertIs(run.CACHE, marker)
                self.assertIs(run.FROZEN_STAGES, marker)
            self.assertEqual(row['verifier_message'], FIELD_ERROR)
            self.assertEqual(row['verifier_class'], 'field_authority')
            with gzip.open(root/'subprogram-verdicts.jsonl.gz', 'rt') as records:
                check = json.loads(records.readline())
            self.assertEqual(check['message'], FIELD_ERROR)
            self.assertEqual(check['function'], 'store_test')


if __name__ == '__main__':
    unittest.main()
