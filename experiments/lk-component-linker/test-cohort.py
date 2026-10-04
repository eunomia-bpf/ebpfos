#!/usr/bin/env python3
"""Exercise the observed staged-helper collision and cohort accounting."""
import importlib.util
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent

def load(name):
    spec = importlib.util.spec_from_file_location(name, HERE / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

route, cohort = load('route'), load('cohort')
ir = '''define void @first(ptr %p, i64 %value) {
  store i64 %value, ptr %p, align 8
  ret void
}
define void @second(ptr %p, i64 %value) {
  store i64 %value, ptr %p, align 8
  ret void
}
'''
for name in ('first', 'second'):
    ir = route.stage_member_store(ir, name, [0, 0, 8])
assert 'ebpfos_function_field_writeback' not in ir
for name in ('first', 'second'):
    assert ir.count('@lk_' + name + '_field_writeback(') == 2
    ir += 'define void @lk_' + name + '_field_writeback(i64 %value) { ret void }\n'
# LLVM cannot define a previously declared function in the same textual file;
# link the staged source and generated definitions as separate modules.
source, helpers = ir.split('define void @lk_first_field_writeback', 1)
with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    (root/'source.ll').write_text(source)
    (root/'helpers.ll').write_text('define void @lk_first_field_writeback' + helpers)
    subprocess.run(['llvm-link', root/'source.ll', root/'helpers.ll', '-o', root/'linked.bc'], check=True)
    text = subprocess.check_output(['llvm-dis', root/'linked.bc', '-o', '-'], text=True)
    assert 'declare void @lk_' not in text
    raw = root/'console.log'
    raw.write_text('LK_BUNDLE_LOAD programs=1 rc=0\nLK_OBJECT_ADMITTED programs=1\nLK_GUEST_RC=0\n')
    assert cohort.admitted(raw, stock_only=True)['pass']
    assert not cohort.admitted(raw)['pass']  # No member-BTF inspection occurred.
manifest = {'components': [{'id':'struct:owned', 'member_functions':['owned','unready']} ]}
coverage = [{'function':f, 'bpf_codegen':'pass', 'verified':'pass'} for f in ('owned','left','right','unready')]
inventory = {f:{'callees': 'right' if f=='left' else ''} for f in ('owned','left','right','unready')}
planned = cohort.plan(manifest, coverage, {'owned':None,'left':None,'right':None}, inventory)
assert planned['cohort_functions']==4 and planned['entry_unavailable']==1
assert {g['id']:g['members'] for g in planned['groups']} == {'struct:owned':['owned'], 'cut:left':['left','right']}
assert not next(g for g in planned['groups'] if g['id']=='struct:owned')['complete_candidate']
print('LK_COHORT_HOST_PASS staged helper definitions resolve separately, stock-only/member accounting, partial candidates')
