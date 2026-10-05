#!/usr/bin/env python3
"""Exercise observed ABI hazards and dependency binding refusals."""
import copy
import importlib.util
import json
from pathlib import Path
import tempfile

HERE = Path(__file__).resolve().parent


def load(name):
    spec = importlib.util.spec_from_file_location(name, HERE / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


bridges, packages = load('import-bridges'), load('package-plan')
btf = bridges.parse_btf("""[1] INT '_Bool' size=1 bits_offset=0 nr_bits=8 encoding=BOOL
[2] STRUCT 'object' size=8 vlen=0
[3] PTR '(anon)' type_id=2
[4] FUNC_PROTO '(anon)' ret_type_id=1 vlen=2
    'arg' type_id=3
    'mode' type_id=1
[5] FUNC 'callee' type_id=4 linkage=static
[6] TYPE_TAG 'user' type_id=3
[7] INT 'unsigned char' size=1 bits_offset=0 nr_bits=8 encoding=(none)
""")
source = 'ebpfos_function_route_register("callee", stub_4, &route_4);'
generated, records = bridges.generate(btf, source, ['callee'])
assert records[0]['return'] == '_Bool' and records[0]['args'][-1] == '_Bool'
assert '__untrusted' not in generated and 'return stub_4(a0, a1);' in generated
wrong = copy.deepcopy(btf)
wrong[4][2] = 'ret_type_id=7 vlen=2'
assert bridges.function_type(wrong, 'callee') != bridges.function_type(btf, 'callee')
for unsafe in ('tagged', 'pointer_result'):
    wrong = copy.deepcopy(btf)
    if unsafe == 'tagged':
        wrong[4][3][0] = ('arg', 6)
    else:
        wrong[4][2] = 'ret_type_id=3 vlen=2'
    try:
        bridges.generate(wrong, source, ['callee'])
    except ValueError:
        pass
    else:
        raise AssertionError(f'{unsafe} import accepted')

with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    caller, callee = root / 'caller', root / 'callee'
    caller.mkdir(); callee.mkdir()
    (caller / 'entries.tsv').write_text('symbol\tentry\tpolicy\ncaller\tentry_caller\tstatic\n')
    (callee / 'entries.tsv').write_text('symbol\tentry\tpolicy\ncallee\tentry_callee\tstatic\n')
    signature = {'symbol': 'callee', 'btf': [{'prototype': 'bool(object*,bool)',
                                           'type_versions': {'object': 'layout-v1'}}]}
    (caller / 'interfaces.json').write_text(json.dumps({'exports': [], 'imports': [signature]}))
    contract = {'exports': [signature], 'imports': []}
    (callee / 'interfaces.json').write_text(json.dumps(contract))
    result = packages.plan([caller, callee])
    assert result['load_order'] == [1, 0] and len(result['bindings']) == 1
    # Both peers import each other, but load while their stable L1 handles
    # remain unbound. SCC resolution must not turn either edge into a local
    # subprogram copy or skip its ABI check.
    caller_signature = {'symbol': 'caller', 'btf': signature['btf']}
    cycle_caller = {'exports': [caller_signature], 'imports': [signature]}
    cycle_callee = {'exports': [signature], 'imports': [caller_signature]}
    (caller / 'interfaces.json').write_text(json.dumps(cycle_caller))
    (callee / 'interfaces.json').write_text(json.dumps(cycle_callee))
    cyclic = packages.plan([caller, callee])
    assert cyclic['dependency_order'] == [{'components': ['0', '1'], 'stubs_first': True}]
    assert len(cyclic['bindings']) == 2
    for mutation in ('prototype', 'version', 'unbound'):
        altered = copy.deepcopy(cycle_callee)
        if mutation == 'prototype':
            altered['exports'][0]['btf'][0]['prototype'] = 'u8(object*,bool)'
        elif mutation == 'version':
            altered['exports'][0]['btf'][0]['type_versions']['object'] = 'layout-v2'
        else:
            altered['exports'] = []
        (callee / 'interfaces.json').write_text(json.dumps(altered))
        try:
            packages.plan([caller, callee])
        except ValueError:
            pass
        else:
            raise AssertionError(f'{mutation} mismatch bound')
print('LK_IMPORT_HOST_PASS bool-width, pointer lifetime, prototype/version refusals, dependency order')
