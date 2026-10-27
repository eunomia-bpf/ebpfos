"""Task source units require all callers and both changed providers."""
import unittest

from runtime.process.task_units import prepare, prepare_routes


def image(*, symbols=('syscall', 'old1', 'old2', 'new1', 'new2'), definitions=(), unresolved=0):
    return dict(functions=[dict(function='helper', source_name='helper', file='/a.c', line=10,
        native_copies=list(symbols), native_definitions=list(definitions),
        unresolved_native_ranges=unresolved)], entries=[dict(symbol=symbol,
        entry_kind='missing_entry' if symbol.startswith('new') else 'reserved_instruction')
        for symbol in symbols])


class TaskUnits(unittest.TestCase):
    def test_complete_inline_unit_needs_no_global_provider_nops(self):
        row = prepare(image(), ['helper'], ['syscall new1 new2', 'syscall old1 old2'])
        self.assertEqual(row['status'], 'prepared')
        self.assertEqual(row['roots'], ['syscall'])
        self.assertEqual(len(row['containing_bodies']), 5)

    def test_missing_resident_mapping_refuses(self):
        row = prepare(image(), ['helper'], ['syscall new1 new2'])
        self.assertEqual(row['status'], 'blocked')
        self.assertIn('unmapped_or_ambiguous_task_body', [r['reason'] for r in row['refusals']])

    def test_changed_provider_must_contain_the_source_unit(self):
        row = prepare(image(symbols=('syscall', 'old1', 'old2', 'new1')), ['helper'],
                      ['syscall new1 new2', 'syscall old1 old2'])
        self.assertEqual(row['status'], 'blocked')
        self.assertIn('target_omits_changed_source', [r['reason'] for r in row['refusals']])

    def test_out_of_line_entry_cannot_be_relabelled_as_a_provider(self):
        row = prepare(image(symbols=('syscall', 'helper', 'new1', 'new2'), definitions=('helper',)),
                      ['helper'], ['syscall new1 new2', 'syscall helper old2'])
        self.assertIn('out_of_line_internal_entry', [r['reason'] for r in row['refusals']])

    def test_unresolved_native_ranges_and_ambiguous_mapping_refuse(self):
        row = prepare(image(unresolved=1), ['helper'],
                      ['syscall new1 new2', 'syscall old1 old2', 'other old1 x'])
        reasons = {r['reason'] for r in row['refusals']}
        self.assertIn('unresolved_native_range', reasons)
        self.assertIn('unmapped_or_ambiguous_task_body', reasons)


class PrivateRoutes(unittest.TestCase):
    def plan(self, *, contract=True, missing=False, wrong_call=False, outside=False, original_body=False, copied_import=False):
        source = image(symbols=('sys','old1','old2',*(['outside'] if outside else []),*(['helper'] if original_body else [])),
                       definitions=('helper',) if original_body else ())
        source['functions'].extend([
            dict(function='bridge',source_name='bridge',file='/a.c',line=11,
                 native_copies=['sys'],native_definitions=[],unresolved_native_ranges=0),
            dict(function='sys',source_name='sys',file='/a.c',line=12,
                 native_copies=['sys'],native_definitions=['sys'],unresolved_native_ranges=0)])
        source['functions'].append(dict(function='imported',source_name='imported',file='/b.c',line=14,
            native_copies=['imported',*(['helper1','helper2'] if copied_import else [])],
            native_definitions=['imported'],unresolved_native_ranges=0))
        source['entries'].append(dict(symbol='imported',entry_kind='reserved_instruction'))
        generations=[]
        for i in [1,2]:
            root,helper='new'+str(i),'helper'+str(i)
            for symbol in [root,helper]:
                if missing and symbol=='helper2':
                    continue
                source['functions'].append(dict(function=symbol,source_name=symbol,file='/a.c',line=13,
                    native_copies=[symbol],native_definitions=[symbol],unresolved_native_ranges=0))
                source['entries'].append(dict(symbol=symbol,entry_kind='missing_entry'))
            generations.append(dict(changes=['helper'],members=['helper','bridge','sys'],roots=['sys'],
                functions=[dict(source='sys',target=root,root=True,forwarder=True,
                                callees=['original' if wrong_call else helper]),
                           dict(source='helper',target=helper,changed=True,root=False,callees=['imported'])]))
        return prepare_routes(source,['helper'],generations,[dict(allowed=True),dict(allowed=contract)],
                              ['sys new1 new2','sys old1 old2'])

    def test_both_separate_helpers_and_their_callers_are_required(self):
        plan=self.plan()
        self.assertEqual(plan['status'],'prepared')
        self.assertEqual(plan['roots'],['sys'])
        self.assertEqual(set(plan['native_helper_targets']),{'helper1','helper2'})

    def test_original_private_definition_is_accounted_without_global_patch(self):
        self.assertEqual(self.plan(original_body=True)['status'],'prepared')

    def test_missing_body_refused_contract_and_wrong_call_refuse(self):
        for arguments,reason in [({'missing':True},'missing_or_ambiguous_route_body'),
                                 ({'contract':False},'route_source_contract_refused'),
                                 ({'wrong_call':True},'route_caller_not_forwarder'),
                                 ({'outside':True},'unmapped_original_route_body'),
                                 ({'copied_import':True},'original_import_copied_into_route')]:
            with self.subTest(arguments=arguments):
                plan=self.plan(**arguments)
                self.assertEqual(plan['status'],'blocked')
                self.assertIn(reason,{r['reason']for r in plan['refusals']})


if __name__ == '__main__':
    unittest.main()
