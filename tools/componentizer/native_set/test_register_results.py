#!/usr/bin/env python3
"""Host refusal controls for a declared native register-result boundary."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--image', type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temporary:
        work = Path(temporary)
        selection = work / 'native.def'
        selection.write_text('NATIVE_FUNCTION(ebpfos_native_get_user_4, ebpfos_native_get_user_4, KF_SLEEPABLE)\n')
        env = {**os.environ, 'EBPFOS_NATIVE_SET': str(selection),
               'EBPFOS_TYPE_BTF': str(args.image.resolve())}
        cases = [
            ('mask32', 'mask', True, True, True, 0, True),
            ('truncate32', 'truncate', True, True, True, 0, True),
            ('role_alias', 'mask', True, True, True, 0, True),
            ('ordinary_lookalike', 'mask', False, True, True, 0, False),
            ('unbound_stack', 'mask', True, False, True, 0, False),
            ('wide_status', 'wide', True, True, True, 0, False),
            ('pointer_status', 'dereference', True, True, True, 0, False),
            ('wrong_value_width', 'mask', True, True, False, 0, False),
            ('address_space', 'mask', True, True, True, 1, False),
        ]
        for label, use, register, stack, sized, space, admitted in cases:
            name = '__ebpfos_asm_role___get_user_4_u_' if label == 'role_alias' else '__get_user_4'
            ptr = 'ptr' if not space else f'ptr addrspace({space})'
            width = 32 if sized else 64
            attributes = (' "ebpfos.asm.register-abi"' if register else '') + (' "ebpfos.asm.stack-identity"' if stack else '')
            body = '%n = ptrtoint ptr %e to i64\n'
            body += {'mask': '%v = and i64 %n, 4294967295\nret i64 %v',
                     'truncate': '%t = trunc i64 %n to i32\n%v = zext i32 %t to i64\nret i64 %v',
                     'wide': 'ret i64 %n',
                     'dereference': '%v = load i64, ptr %e\nret i64 %v'}[use]
            source = work / (label + '.ll')
            source.write_text(f'''target triple = "bpf"
declare {{ ptr, i{width} }} @{name}({ptr}) #0
define i64 @caller({ptr} %address) {{
 %r = call {{ ptr, i{width} }} @{name}({ptr} %address)
 %e = extractvalue {{ ptr, i{width} }} %r, 0
 {body}
}}
attributes #0 = {{{attributes} }}
''')
            result = subprocess.run(['opt-18', '-load-pass-plugin=' + str(args.plugin.resolve()),
                '-passes=ebpfos-native-set,verify', '-S', str(source), '-o', '-'],
                capture_output=True, text=True, env=env, check=True)
            assert ('call i32 @ebpfos_native_get_user_4' in result.stdout) == admitted, label
            print(label, 'bound' if admitted else 'refused')


if __name__ == '__main__':
    main()
