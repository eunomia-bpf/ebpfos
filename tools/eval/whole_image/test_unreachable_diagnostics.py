"""A structural exit failure precedes all instruction-budget accounting."""
import unittest
from verifier_diagnostics import verifier_failure,classify
from report import owner, cause, failure_clusters
import run

class UnreachableDiagnostics(unittest.TestCase):
    def test_real_rcu_requirement_keeps_its_call_pc_and_distinct_context(self):
        for name in ['find_task_by_vpid','another_native']:
            diagnostic=f'kernel func {name} requires RCU critical section protection'
            text='22: (85) call '+name+'#58645\n'+diagnostic+'\nprocessed 21 insns (limit 1000000)\n'
            self.assertEqual(verifier_failure(text),(diagnostic,22))
            self.assertEqual(classify(diagnostic),'program_context')
            row=dict(compiled=True,verification='verifier_failure',verifier_class=classify(diagnostic),verifier_message=diagnostic)
            self.assertEqual(cause(row),'program_context: native call requires RCU critical section protection')
            later=text+'23: (79) r0 = *(u64 *)(r1 +0)\nR1 invalid mem access \'scalar\'\n'
            self.assertEqual(verifier_failure(later),("R1 invalid mem access 'scalar'",23))

    def test_scalar_minus_pointer_is_an_explicit_operation_refusal(self):
        diagnostic='R2 tried to subtract pointer from scalar'
        self.assertEqual(verifier_failure('8: (1f) r2 -= r1\n'+diagnostic+'\nprocessed 8 insns (limit 1000000)\n'),(diagnostic,8))
        self.assertEqual(classify(diagnostic),'pointer_provenance')

    def test_both_measured_layouts_keep_the_structural_diagnostic(self):
        for functions in ['func#0 @0\nfunc#1 @4\n','func#0 @0\nfunc#1 @6\nfunc#2 @25\nfunc#3 @27\n']:
            error='last insn is not an exit or jmp'
            text=functions+error+'\nprocessed 0 insns (limit 1000000) max_states_per_insn 0\n'
            self.assertEqual(verifier_failure(text),(error,None))
            self.assertEqual(classify(error),'instruction')
            self.assertEqual(owner('instruction: '+error,[]),'U')

    def test_statistics_alone_do_not_claim_an_exhausted_budget(self):
        for processed in [0,19,999999]:
            self.assertEqual(classify(f'processed {processed} insns (limit 1000000)'),'no_diagnostic')

    def test_real_exhausted_budget_retains_its_category(self):
        for processed in [1000000,1000001]:
            self.assertEqual(classify(f'processed {processed} insns (limit 1000000)'),'verifier_limit')
        self.assertEqual(classify('BPF program is too large. Processed 1000001 insn'),'verifier_limit')

    def test_measured_attachment_refusals_keep_zero_work_and_unchecked_bodies(self):
        rows = []
        for name in ['migrate_enable', '___migrate_enable']:
            diagnostic = f"Attaching tracing programs to function '{name}' is rejected."
            text = ('func#0 @0\nfunc#1 @3\n'+diagnostic+'\n'
                    'processed 0 insns (limit 1000000) max_states_per_insn 0\n')
            self.assertEqual(verifier_failure(text), (diagnostic, None))
            row = dict(id=len(rows), function=name, compiled=True, compiler_stage='compiled')
            run.apply_verdict(row, dict(rc=-22, errno=22, stage='load'), text, '')
            self.assertEqual(row['own_body_verdict'], 'not_checked')
            self.assertFalse(row['admitted'])
            self.assertEqual(row['subprogram_verdicts'], [])
            self.assertEqual(row['load_verifier_class'], 'attachment')
            rows.append(row)
        cluster, = failure_clusters(rows, [])
        self.assertEqual(cluster['cause'], 'attachment: native function rejects tracing attachment')
        self.assertEqual(cluster['functions'], 2)
        self.assertEqual(cluster['owner'], 'RT / P')

    def test_measured_sleepable_context_stop_supersedes_optional_argument_note(self):
        diagnostic = ('sleepable global function __x64_sys_sched_setaffinity() '
                      'called in non-sleepable prog')
        text = ("arg#0 reference type('UNKNOWN ') size cannot be determined: -22\n"
                '0: (18) r1 = 0xffff888009f20950\n2: (85) call pc+2\n'+diagnostic+'\n'
                'processed 2 insns (limit 1000000) max_states_per_insn 0\n')
        self.assertEqual(verifier_failure(text), (diagnostic, 2))
        self.assertEqual(classify(diagnostic), 'program_context')
        row = dict(id=1, function='__x64_sys_sched_setaffinity', compiled=True,
                   compiler_stage='compiled')
        run.apply_verdict(row, dict(rc=-22, errno=22, stage='load'), text, '')
        self.assertEqual(row['own_body_verdict'], 'not_checked')
        self.assertFalse(row['admitted'])
        self.assertEqual(cause(row),
                         'program_context: sleepable global called from non-sleepable program')
        self.assertEqual(owner(cause(row), []), 'RT / P')

    def test_earlier_context_message_does_not_replace_a_later_stop(self):
        text = ("Attaching tracing programs to function 'earlier' is rejected.\n"
                '4: (7b) *(u64 *)(r1 +0) = r2\n'
                'pointer store: destination is not writable\nprocessed 4 insns (limit 1000000)\n')
        self.assertEqual(verifier_failure(text),
                         ('pointer store: destination is not writable', 4))

    def test_measured_non_function_btf_reference_is_not_work_statistics(self):
        for btf_id in [33903, 31]:
            diagnostic = f'kernel btf_id {btf_id} is not a function'
            text = diagnostic+'\nprocessed 0 insns (limit 1000000) max_states_per_insn 0\n'
            self.assertEqual(verifier_failure(text), (diagnostic, None))
            row = dict(id=1, function='sched_domains_mutex_lock', compiled=True,
                       compiler_stage='compiled')
            run.apply_verdict(row, dict(rc=-22, errno=22, stage='load'), text, '')
            self.assertEqual(row['own_body_verdict'], 'not_checked')
            self.assertFalse(row['admitted'])
            self.assertEqual(row['subprogram_verdicts'], [])
            self.assertEqual(cause(row),
                             'native_catalog: referenced kernel BTF ID is not a function')
            self.assertEqual(owner(cause(row), []), 'P')

if __name__=='__main__':unittest.main()
