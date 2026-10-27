"""Nominal C identity must survive equal LLVM shapes and hidden record uses."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


@unittest.skipUnless(os.environ.get('RT_SOURCE_POPULATION'), 'set RT_SOURCE_POPULATION to the Clang plugin')
class SourcePopulation(unittest.TestCase):
    def inspect(self, body, *, debug_prefix=None):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source, result = root/'input.c', root/'records.json'
            source.write_text(body)
            flags = ['-fdebug-prefix-map='+str(root)+'='+debug_prefix] if debug_prefix else []
            subprocess.run(['clang-18', *flags, '-fsyntax-only', '-Xclang', '-load', '-Xclang',
                os.environ['RT_SOURCE_POPULATION'], '-Xclang', '-add-plugin', '-Xclang',
                'ebpfos-source-population', '-Xclang', '-plugin-arg-ebpfos-source-population',
                '-Xclang', str(result), str(source)], check=True, capture_output=True)
            return json.loads(result.read_text())

    def test_debug_prefix_map_preserves_actual_and_debug_source_names(self):
        result = self.inspect('struct state {int left,right;}; static struct state values;'
                              'int f(void){return values.left;}', debug_prefix='/frozen')
        record = result['records'][0]
        self.assertTrue(record['file'].endswith('/input.c'))
        self.assertNotEqual(record['file'], '/frozen/input.c')
        self.assertEqual(record['debug_file'], '/frozen/input.c')

    def test_distinct_types_with_equal_shapes_keep_separate_populations(self):
        result = self.inspect('''
struct private_state { int left,right; };
struct argument_state { int left,right; };
static struct private_state values;
int read_value(void) { return values.left+values.right; }
int read_argument(struct argument_state *p) { return p->left; }
''')
        candidates = [r for r in result['records'] if r['source_candidate']]
        self.assertEqual([r['name'] for r in candidates], ['private_state'])
        self.assertEqual([o['name'] for o in candidates[0]['objects']], ['values'])

    def test_pointer_cast_and_address_escape_refuse(self):
        for body, reason in [
            ('int f(void *p) { return ((struct state *)p)->left; }', 'record_pointer_cast'),
            ('typedef struct state *(*getter)(void); static getter callback; int f(void){return callback()->left;}', 'pointer_or_embedded_population'),
            ('extern void keep(void *); void f(void) { keep(&values); }', 'whole_object_or_address_escape'),
            ('int f(void) { return ((struct state){1,2}).left; }', 'anonymous_or_temporary_population'),
            ('static int offset = __builtin_offsetof(struct state,right);', 'non_function_layout_constant')]:
            with self.subTest(reason=reason):
                result = self.inspect('struct state {int left,right;}; static struct state values;'+body)
                self.assertEqual(result['source_candidates'], 0)
                self.assertIn(reason, result['records'][0]['refusals'])

    def test_whole_fill_is_only_a_candidate_pending_llvm(self):
        result = self.inspect('''
struct state { int left,right; }; static struct state values;
void clear(void) { __builtin_memset(&values,0,sizeof(values)); }
int read_value(void) { return values.left; }
''')
        self.assertEqual(result['source_candidates'], 1)
        self.assertEqual(result['records'][0]['whole_fill_candidates'], 1)

    def test_reordered_source_keeps_named_initializers_and_algorithm(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source, variant = root/'old.c', root/'new.c'
            source.write_text('struct state { int left; int right; };'
                'static struct state values={.left=2,.right=5};'
                'int main(void){return values.left*7+values.right;}')
            subprocess.run(['clang-18', '-fsyntax-only', '-Xclang', '-load', '-Xclang',
                os.environ['RT_SOURCE_POPULATION'], '-Xclang', '-add-plugin', '-Xclang',
                'ebpfos-source-population', '-Xclang', '-plugin-arg-ebpfos-source-population',
                '-Xclang', str(root/'records.json'), '-Xclang', '-plugin-arg-ebpfos-source-population',
                '-Xclang', str(variant), str(source)], check=True, capture_output=True)
            for index, path in enumerate([source, variant]):
                executable = root/str(index)
                subprocess.run(['clang-18', str(path), '-o', str(executable)], check=True, capture_output=True)
                self.assertEqual(subprocess.run([str(executable)]).returncode, 19)
            self.assertLess(variant.read_text().index('int right;'), variant.read_text().index('int left;'))

    def test_reorder_refuses_positional_values_that_would_change_meaning(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source, variant = root/'old.c', root/'new.c'
            source.write_text('struct state { int left; int right; };'
                'static struct state values={2,5}; int f(void){return values.left;}')
            result = subprocess.run(['clang-18', '-fsyntax-only', '-Xclang', '-load', '-Xclang',
                os.environ['RT_SOURCE_POPULATION'], '-Xclang', '-add-plugin', '-Xclang',
                'ebpfos-source-population', '-Xclang', '-plugin-arg-ebpfos-source-population',
                '-Xclang', str(root/'records.json'), '-Xclang', '-plugin-arg-ebpfos-source-population',
                '-Xclang', str(variant), str(source)], capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(variant.exists())


@unittest.skipUnless(os.environ.get('RT_SOURCE_POPULATION') and os.environ.get('RT_NOMINAL_POPULATION'),
                     'set RT_SOURCE_POPULATION and RT_NOMINAL_POPULATION')
class NominalFootprint(unittest.TestCase):
    def inspect(self, body, *, stale_member=False):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source, records, bitcode, result = (root/name for name in
                ['input.c', 'records.json', 'input.bc', 'footprint.json'])
            source.write_text('struct state {int left,right;}; static struct state values;'+body)
            subprocess.run(['clang-18', '-g', '-O1', '-Xclang', '-disable-llvm-passes',
                '-emit-llvm', '-c', '-Xclang', '-load', '-Xclang', os.environ['RT_SOURCE_POPULATION'],
                '-Xclang', '-add-plugin', '-Xclang', 'ebpfos-source-population',
                '-Xclang', '-plugin-arg-ebpfos-source-population', '-Xclang', str(records),
                str(source), '-o', str(bitcode)], check=True, capture_output=True)
            self.assertEqual(json.loads(records.read_text())['source_candidates'], 1)
            if stale_member:
                document = json.loads(records.read_text())
                document['records'][0]['fields'][0]['name'] = 'old_left'
                records.write_text(json.dumps(document))
            subprocess.run([os.environ['RT_NOMINAL_POPULATION'], str(bitcode), str(records),
                            str(result)], check=True, capture_output=True)
            return json.loads(result.read_text())['records'][0]

    def test_actual_full_fill_and_field_load(self):
        row = self.inspect('void clear(void){__builtin_memset(&values,0,sizeof(values));}'
                           'int read_value(void){return values.left;}')
        self.assertTrue(row['ir_candidate'])
        self.assertEqual(row['whole_fills'], 1)

    def test_stale_source_member_names_refuse(self):
        row = self.inspect('int f(void){return values.left;}', stale_member=True)
        self.assertFalse(row['ir_candidate'])
        self.assertIn('source_member_identity_differs', row['refusals'])

    def test_hidden_uses_still_refuse_after_source_discovery(self):
        for body, reason in [
            ('void clear(void){__builtin_memset(&values,0,4);}', 'unclosed_record_address_use'),
            ('extern void keep(void *); void f(void){keep(&values.left);}', 'unclosed_record_address_use'),
            ('long long f(void){return *(long long *)&values.left;}', 'cross_field_memory_access'),
            ('asm(".quad values"); int f(void){return values.left;}', 'assembly_object_reference')]:
            with self.subTest(reason=reason):
                row = self.inspect(body)
                self.assertFalse(row['ir_candidate'])
                self.assertIn(reason, row['refusals'])


class SourceUsers(unittest.TestCase):
    def test_missing_folded_source_user_cannot_disappear_from_plan(self):
        from runtime.link.source_populations import user_units
        record = dict(users=[dict(file='/frozen/a.c', line=12, name='folded')])
        result = user_units(record, dict(functions=[], entries=[]), Path('/frozen'), Path('/original'))
        self.assertFalse(result['source_users_closed'])
        self.assertEqual(result['source_user_failures'][0]['reason'], 'missing_source_user')


if __name__ == '__main__':
    unittest.main()
