"""Population candidates must keep object escapes and nominal types explicit."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


@unittest.skipUnless(os.environ.get('RT_STATIC_POPULATION'), 'set RT_STATIC_POPULATION to the built reader')
class StaticPopulation(unittest.TestCase):
    def compile(self, root, name, body):
        source = root/(name+'.c')
        source.write_text(body)
        result = root/(name+'.bc')
        subprocess.run(['clang-18', '-g', '-O0', '-Xclang', '-disable-O0-optnone',
                        '-emit-llvm', '-c', str(source), '-o', str(result)],
                       check=True, capture_output=True)
        return result

    def inspect(self, source):
        result = subprocess.run([os.environ['RT_STATIC_POPULATION'], str(source)],
                                check=True, capture_output=True)
        return json.loads(result.stdout)

    def test_private_fields_and_unrelated_assembly_do_not_escape(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = self.compile(root, 'private', '''
struct state { unsigned long left, right; };
static struct state values = {11,7};
unsigned long read_state(void) { return values.left*3+values.right; }
void write_state(unsigned long value) { values.left=value; }
asm(".text\\n.globl other\\n.type other,@function\\nother:\\nretq\\n.size other,.-other\\n");
''')
            result = self.inspect(source)
            candidates = [row for row in result['records'] if row['status']=='candidate']
            self.assertEqual(len(candidates), 1)
            self.assertEqual(candidates[0]['objects'], ['values'])
            self.assertEqual(set(candidates[0]['users']), {'read_state','write_state'})

    def test_pointer_population_and_escaped_address_are_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for label, operation, reason in [
                ('argument', 'unsigned long f(struct state *p) { return p->left+values.right; }',
                 'source_pointer_population'),
                ('escape', 'extern void retain(void *); unsigned long f(void) { retain(&values); return values.left; }',
                 'escaped_or_non_field_object_use')]:
                source = self.compile(root, label, 'struct state { unsigned long left,right; };\n'
                    'static struct state values = {11,7};\n'+operation)
                result = self.inspect(source)
                self.assertEqual(result['source_candidates'], 0)
                self.assertTrue(any(reason in row['refusals'] for row in result['records']))

    def test_merged_ir_shapes_do_not_merge_source_declarations(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sources = [self.compile(root, name, 'struct state { unsigned long left,right; };\n'
                f'static struct state values_{name} = {{11,7}};\n'
                f'unsigned long read_{name}(void) {{ return values_{name}.left+values_{name}.right; }}\n')
                for name in ['a','b']]
            merged = root/'merged.bc'
            subprocess.run(['llvm-link-18', *map(str,sources), '-o', str(merged)],
                           check=True, capture_output=True)
            result = self.inspect(merged)
            for row in result['records']:
                if len(row['objects']) > 1:
                    self.assertIn('distinct_source_record_declarations', row['refusals'])


if __name__ == '__main__':
    unittest.main()
