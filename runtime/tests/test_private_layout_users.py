"""Layout changes publish all private holders without patching the member."""
import copy
import json
from pathlib import Path
import subprocess

from tests.toolchain import build
from runtime.link.layout_users import discover, publication

ROOT=Path(__file__).resolve().parents[2]


def prepare_private_users(work,plugin,reader):
    source=ROOT/'runtime/tests/type_user_functions.c'
    offset=ROOT/'runtime/tests/type_user_offset.c'
    flags=['-DRT_USERS_PRIVATE=1']
    subprocess.run(['clang-18','-g','-O2','-fno-pie','-no-pie',*flags,source,
        offset,ROOT/'runtime/tests/type_user_host.c','-o',work/'native'],check=True)
    facts=[]
    for number,path in enumerate([source,offset]):
        subprocess.run(['clang-18','-g','-O2',*flags,'-emit-llvm','-c',path,'-o',work/(str(number)+'.bc')],check=True)
        facts.append(discover(path,flags,['rt_layout'],plugin=plugin,out=work/('users'+str(number)+'.json')))
    subprocess.run(['llvm-link-18',work/'0.bc',work/'1.bc','-o',work/'source.bc'],check=True)
    inventory=json.loads(subprocess.check_output([reader,work/'source.bc',work/'native']))
    # This fixture declares only its reserved entry slots callable. Without
    # that input the reader can replace layout_sum through all its call sites,
    # so it is an independent component instead of the intended private copy.
    callables=work/'declared-native.txt'
    callables.write_text(''.join(e['symbol']+'\n' for e in inventory['entries']
                                if e['entry_kind']=='reserved_instruction'))
    catalog=json.loads(subprocess.check_output([reader,work/'source.bc',work/'native',
        '--native-symbols',callables,'--components']))
    plan=publication(catalog,facts,inventory,['rt_layout'])
    return facts,inventory,catalog,plan


def test_private_layout_member_publishes_each_holder(tmp_path):
    plugin=build('migrate/layout_users.cpp',plugin=True)
    reader=build('component_link/link_units.cpp')
    facts,inventory,catalog,plan=prepare_private_users(tmp_path,plugin,reader)
    # A source diagnostic must not discard available entry bindings from this
    # unit or its independently prepared peers.
    from runtime.link.link_units import units, transaction
    prepared=units(inventory)
    observed=copy.deepcopy(prepared)
    observed[0]['refusals'].append(dict(symbol='diagnostic',reason='source_observation_gap'))
    selected=transaction(observed,[row['function']for row in observed])
    assert set(selected['symbols'])=={symbol for row in observed for symbol in row['symbols']}
    assert any(row['reason']=='source_observation_gap'for row in selected['refusals'])
    holders=[c for c in catalog['components']if'layout_sum'in c['members']]
    assert len(holders)==2
    assert {tuple(c['entry_points'])for c in holders}=={('rt_users_read',),('rt_users_add',)}
    assert all(c['private_members']==['layout_sum']for c in holders)
    # AOT placement has different machine addresses and need not repeat the
    # original Native DWARF. The original ELF still owns source/copy identity.
    placement=tmp_path/'placement'
    subprocess.run(['clang-18','-O2','-g0','-fno-pie','-no-pie',
        '-Wl,-Ttext=0x600000','-DRT_USERS_PRIVATE=1',
        ROOT/'runtime/tests/type_user_functions.c',ROOT/'runtime/tests/type_user_offset.c',
        ROOT/'runtime/tests/type_user_host.c','-o',placement],check=True)
    placed=json.loads(subprocess.check_output([reader,tmp_path/'source.bc',tmp_path/'native',
        '--entry-image',placement,'--native-symbols',tmp_path/'declared-native.txt','--components']))
    assert placed['functions']==catalog['functions']
    assert placed['entry_image']==str(placement)
    original={e['symbol']:e for e in catalog['entries']}
    actual={e['symbol']:e for e in placed['entries']}
    for name in ('rt_users_read','rt_users_add','rt_users_offset'):
        assert actual[name]['entry_kind']=='reserved_instruction'
        assert actual[name]['address']!=original[name]['address']
        assert actual[name]['site']>=0x600000
    assert sorted((c['root_function'],c['private_members'],c['entry_bindings'])
                  for c in placed['components'])==sorted(
        (c['root_function'],c['private_members'],c['entry_bindings'])
        for c in catalog['components'])
    # A reserved instruction without a kernel callable record is an unbound
    # publication target, independently of the original calling convention.
    names=tmp_path/'native-symbols.txt'
    names.write_text('rt_users_read\nrt_users_offset\n')
    unbound=json.loads(subprocess.check_output([reader,tmp_path/'source.bc',tmp_path/'native',
        '--entry-image',placement,'--native-symbols',names,'--components']))
    entry=next(e for e in unbound['entries']if e['symbol']=='rt_users_add')
    assert entry['entry_kind']=='reserved_instruction'
    assert not entry['publication_binding_available']
    assert not entry.get('private_to_holders')
    assert all(binding['target']!='rt_users_add'for component in unbound['components']
               for binding in component['entry_bindings'])
    # The paired-input option is sufficient to consume its actual remarks;
    # repeating the same path positionally must not count the module twice.
    remarks=tmp_path/'empty.opt.yaml'; remarks.write_text('')
    paired=[reader,tmp_path/'source.bc',tmp_path/'native','--inline-input',remarks,tmp_path/'source.bc']
    for argv in (paired,[*paired,remarks]):
        observed=json.loads(subprocess.check_output(argv))
        assert observed['inline_record_input_modules']==1
        assert observed['optimization_inline_records']==0
    # Missing records remain explicit expected-unit gaps, while the available
    # empty remark stream and input still pass through the same parser.
    command=tmp_path/'unit.cmd'; command.write_text('clang-18 -g -O2 -emit-llvm -c type_user_functions.c')
    receipt=tmp_path/'native-link.json'
    receipt.write_text(json.dumps(dict(native_inline_inputs=dict(frontend=[
        dict(object='unit.o',command=str(command),input=str(tmp_path/'source.bc'),remarks=str(remarks)),
        dict(object='missing.o',command=None,input=None,remarks=None)],lto=None))))
    observed=json.loads(subprocess.check_output([reader,tmp_path/'source.bc',tmp_path/'native',
        '--inline-inputs',receipt]))
    evidence=observed['inline_input_coverage']
    assert evidence['expected_frontend']==2 and evidence['observed_frontend']==1
    assert evidence['observed_lto']==0 and evidence['consumed_pairs']==1
    assert 'missing_optimizer_input:missing.o' in evidence['gaps']
    # Paired remarks retain raw optimizer names while the physical object
    # namespace comes from the actual producer, including discarded weak C.
    import shlex
    pref=tmp_path/'paired-prefix'; pref.mkdir()
    header=pref/'inner.h'
    header.write_text('static __attribute__((always_inline)) inline long inner(long x) { return x*7+11; }\n')
    bodies=dict(weak='#include "inner.h"\n__attribute__((weak)) long selected(long x) { return inner(x); }\n',
        strong='#include "inner.h"\n__attribute__((noinline)) long selected(long x) { return x*3+19; }\nlong (*volatile keep_inner)(long)=inner;\n',
        caller='extern long selected(long); extern long (*volatile keep_inner)(long);\nint main(int n,char **v) { return selected(n)+keep_inner(n); }\n')
    frontend=[]
    for name,text in bodies.items():
        source=pref/(name+'.c'); source.write_text(text)
        argv=['clang-18','-O2','-g','-save-temps=obj','-fsave-optimization-record',
            '-foptimization-record-passes=inline','-c','-o',str(pref/(name+'.o')),str(source)]
        subprocess.run(argv,cwd=pref,check=True)
        command=pref/(name+'.cmd');command.write_text(shlex.join(argv)+'\n')
        frontend.append(dict(object=name+'.o',symbol_prefix='relocated_',command=str(command),
            input=str(pref/(name+'.bc')),remarks=str(pref/(name+'.opt.yaml'))))
    subprocess.run(['llvm-link-18',*[pref/(name+'.bc') for name in bodies],'-o',pref/'combined.bc'],check=True)
    subprocess.run(['opt-18','-passes=globaldce',pref/'combined.bc','-o',pref/'source.bc'],check=True)
    subprocess.run(['clang-18','-O2','-g','-fno-pie','-no-pie','-ffunction-sections','-fdata-sections',
        '-Wl,--gc-sections',pref/'source.bc','-o',pref/'native'],check=True)
    subprocess.run(['llvm-objcopy-18','--prefix-symbols=relocated_',pref/'native',pref/'native-prefixed'],check=True)
    namespace=build('native_set/namespace_private_bodies.cpp')
    subprocess.run([namespace,'--prefix',pref/'source.bc','relocated_',pref/'prefixed.bc'],check=True)
    archive=pref/'vmlinux.a'
    subprocess.run(['llvm-ar-18','rcsT',archive,*[pref/(name+'.o') for name in bodies]],check=True)
    receipt=pref/'native-link.json'
    receipt.write_text(json.dumps(dict(native_inline_inputs=dict(source_archive=str(archive),frontend=frontend,lto=None))))
    namespaced=json.loads(subprocess.check_output([reader,pref/'prefixed.bc',pref/'native-prefixed',
        '--inline-inputs',receipt]))
    discarded=namespaced['discarded_weak_inline_owners']
    assert any(row['symbol']=='relocated_selected' and row['file']==str(pref/'weak.c') and
               row['winning_file']==str(pref/'strong.c') for row in discarded)
    assert namespaced['optimization_inline_records']>0
    del frontend[0]['symbol_prefix']
    receipt.write_text(json.dumps(dict(native_inline_inputs=dict(source_archive=str(archive),frontend=frontend,lto=None))))
    unknown=json.loads(subprocess.check_output([reader,pref/'prefixed.bc',pref/'native-prefixed',
        '--inline-inputs',receipt]))
    assert 'missing_native_symbol_prefix:weak.o' in unknown['inline_input_coverage']['gaps']
    assert not any(row['symbol']=='relocated_selected' for row in unknown['discarded_weak_inline_owners'])
    assert plan['targets']==['rt_users_add','rt_users_offset','rt_users_read']
    assert 'layout_sum'in plan['users'] and len(plan['components'])==3
    # Filtering the summary does not erase forwarding users derived from the
    # retained source flow. Both private holders must still be included.
    only_member=copy.deepcopy(facts)
    for fact in only_member:
        for record in fact['records']:
            record['users']=[u for u in record['users']if u['name']=='layout_sum']
    private=publication(catalog,only_member,inventory,['rt_layout'])
    assert private['targets']==['rt_users_add','rt_users_read']
    assert private['users']==['layout_sum','rt_users_add','rt_users_read']
    # Opaque lifetime users use exactly the same private-member closure.
    lifetime=publication(catalog,only_member,inventory,['rt_layout'],
                         population_users={'rt_layout':['layout_sum']})
    assert lifetime['targets']==private['targets']
