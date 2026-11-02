"""F1 native illustration and destructive-order counterexamples; no KVM."""
from pathlib import Path
import subprocess


def test_inplace_records_order_and_frame(tmp_path):
    examples = Path(__file__).resolve().parents[1] / 'formal/Instances/Examples'
    program = tmp_path / 'inplace-records'
    subprocess.run(['make', '-C', str(examples), f'OUT={tmp_path}',
                    'CC=clang-18', str(program)], check=True)
    result = subprocess.run([program], capture_output=True, text=True, check=True)
    assert 'added-field independence and guards passed' in result.stdout
    source = tmp_path / 'wrong_order.c'
    source.write_text(r'''#include "inplace_records.h"
#include <assert.h>
int main(void)
{
    uint32_t bad_input[2] = {11, 0};
    const uint32_t saved_input = bad_input[0];
    bad_input[0] = 7;
    bad_input[1] = bad_input[0];
    assert(bad_input[1] == 7 && saved_input == 11);
    uint32_t bad_fields[3] = {11, 22, 0};
    uint32_t good_fields[3] = {11, 22, 0};
    bad_fields[0] = 7;
    bad_fields[1] = bad_fields[0];
    bad_fields[2] = bad_fields[1];
    inplace_grow(good_fields, 1, 7);
    assert(bad_fields[1] == 7 && bad_fields[2] == 7);
    assert(good_fields[0] == 7 && good_fields[1] == 11 && good_fields[2] == 22);
    uint32_t compact[5] = {0xa5, 7, 11, 22, 0x5a};
    inplace_compact(compact + 1, 1);
    assert(compact[0] == 0xa5 && compact[4] == 0x5a);
    assert(compact[1] == 11 && compact[2] == 22 && compact[3] == 22);
    return 0;
}
''')
    negative = tmp_path / 'wrong-order'
    subprocess.run(['clang-18', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror',
                    '-I', str(examples), str(source), str(examples / 'inplace_records.c'),
                    '-o', str(negative)], check=True)
    subprocess.run([negative], check=True)
