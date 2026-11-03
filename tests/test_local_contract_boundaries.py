"""Scalar state admission does not by itself prove effect commutation."""
from pathlib import Path
import subprocess


def test_mutual_state_safety_is_not_effect_independence(tmp_path):
    root = Path(__file__).resolve().parents[1]
    examples = root / 'formal/Instances/Examples'
    source = tmp_path / 'local_contract.c'
    source.write_text(r'''#include "state_contract.h"
#include "field_readers.h"
#include <assert.h>
int main(void)
{
    const struct rt_state_field one = {
        .name="key", .meaning="scalar key", .offset=0, .bits=32,
        .accept_min=0, .accept_max=3, .write_min=1, .write_max=1, .writes=1
    };
    struct rt_state_field two = one; two.write_min=2; two.write_max=2;
    const struct rt_state_contract first = {
        .object="shared", .layout="two-u32", .protocol="original lifetime",
        .fields=&one, .count=1
    };
    struct rt_state_contract second = first; second.fields=&two;
    struct rt_state_error error;
    assert(!rt_state_compatible(&first, &second, &error));
    assert(!rt_state_admit_peer(&first, &second, &error));
    struct field_record a = {0, 0}, b = {0, 0};
    field_set_key32(&a, 1); field_set_key32(&a, 2);
    field_set_key32(&b, 2); field_set_key32(&b, 1);
    assert(field_key32(&a) == 2 && field_key32(&b) == 1);
    assert(field_key32(&a) != field_key32(&b));
    return 0;
}
''')
    program = tmp_path / 'local-contract'
    subprocess.run(['clang-18', '-std=gnu11', '-O2', '-Wall', '-Wextra', '-Werror',
                    '-I', str(root / 'runtime/link'), '-I', str(examples),
                    str(source), str(root / 'runtime/link/state_contract.c'),
                    str(examples / 'field_readers.c'), '-o', str(program)], check=True)
    subprocess.run([program], check=True)
