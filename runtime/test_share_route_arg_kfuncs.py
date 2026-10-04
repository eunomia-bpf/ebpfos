#!/usr/bin/env python3
"""Safety checks for shared typed route argument accessors."""

import unittest

from share_route_arg_kfuncs import share


def accessor(name, pointer_type, route, slot):
    return (f'__bpf_kfunc {pointer_type} {name}(u64 token)\n'
            '{\n'
            f'\treturn ({pointer_type})ebpfos_function_route_pointer_arg('
            f'route_{route}, token, {slot});\n'
            '}\n')


class SharedAccessors(unittest.TestCase):
    def test_only_identical_type_and_slot_share(self):
        names = [f'bpf_ebpfos_function_arg_{digest}_{slot}'
                 for digest, slot in [('a' * 12, 0), ('b' * 12, 0),
                                      ('c' * 12, 1), ('d' * 12, 0)]]
        definitions = [accessor(name, kind, route, slot)
                       for (name, kind, route, slot) in zip(
                           names, ['struct inode *', 'struct inode *',
                                   'struct inode *', 'struct dentry *'],
                           range(4), [0, 0, 1, 0])]
        source = ('__bpf_kfunc_start_defs();\n' + ''.join(definitions) +
                  '__bpf_kfunc_end_defs();\n'
                  'BTF_KFUNCS_START(ebpfos_function_arg_ids)\n' +
                  ''.join(f'BTF_ID_FLAGS(func, {name}, KF_RET_NULL)\n'
                          for name in names) +
                  'BTF_KFUNCS_END(ebpfos_function_arg_ids)\n')
        output, mapping, count = share(source)
        self.assertEqual(count, 3)
        self.assertEqual(mapping[names[0]], mapping[names[1]])
        self.assertNotEqual(mapping[names[0]], mapping[names[2]])
        self.assertNotEqual(mapping[names[0]], mapping[names[3]])
        self.assertEqual(output.count('BTF_ID_FLAGS(func,'), 3)
        self.assertIn('route_0, token, 0', output)
        self.assertIn('route_1, token, 0', output)

    def test_mismatched_slot_is_rejected(self):
        name = 'bpf_ebpfos_function_arg_' + 'a' * 12 + '_0'
        source = (accessor(name, 'struct inode *', 0, 1) +
                  '__bpf_kfunc_end_defs();\n'
                  'BTF_KFUNCS_START(ebpfos_function_arg_ids)\n'
                  f'BTF_ID_FLAGS(func, {name}, KF_RET_NULL)\n')
        with self.assertRaisesRegex(ValueError, 'type or slot changed'):
            share(source)


if __name__ == '__main__':
    unittest.main()
