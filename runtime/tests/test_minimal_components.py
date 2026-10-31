"""Minimal partitioning follows real IR calls and final native inline copies."""
import json
import os
from pathlib import Path
import subprocess
import pytest

from runtime.link.component_version import ComponentVersion

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("shared_header",[False,True])
@pytest.mark.parametrize("result",["pointer","scalar"])
@pytest.mark.parametrize("via_bridge",[False,True])
def test_native_constant_results_republish_their_callers(tmp_path,shared_header,result,via_bridge):
    objtool=os.environ.get('RT_NATIVE_OBJTOOL')
    if not objtool:pytest.skip('set RT_NATIVE_OBJTOOL to the configured Linux objtool')
    base=tmp_path
    cases=(result,'argument','table_argument') if result=='scalar' else (result,)
    for behavior in cases:
        tmp_path=base/behavior;tmp_path.mkdir()
        factory = ('typedef long (*method)(long);\n'
                   'static __attribute__((noinline,optnone)) long original(long x) {return x+7;}\n'
                   'static __attribute__((noinline,optnone)) long selected(long x) {return x+307;}\n'
                   '__attribute__((noinline,optnone)) FACTORY method factory(void) {return original;}\n'
                   if behavior=='pointer' else
                   '__attribute__((noinline,optnone)) FACTORY long factory(void) {return 7;}\n' if behavior=='scalar' else
                   '__attribute__((noinline)) FACTORY long factory(long value) {return value;}\n')
        units=[];objects=[];records=[]
        header=tmp_path/'factory.h';header.write_text(factory)
        for name in (['left','right'] if shared_header else ['left']):
            source=tmp_path/(name+'.c')
            header.write_text(factory)
            argument=behavior in ('argument','table_argument')
            table=('struct forwarding {long (*run)(long);};\n'
                   'static const struct forwarding forwarded __attribute__((used))={factory};\n'
                   if behavior=='table_argument' else '')
            target='forwarded.run' if table else 'factory'
            if table and via_bridge:
                # A void-return caller can also contain the substituted result.
                bridge='static __attribute__((noinline)) void bridge(long x) {saved='+target+'(x);}\n'
                operation='bridge(x);'
            else:
                bridge=('static __attribute__((noinline,optnone)) '+
                        ('method' if behavior=='pointer' else 'long')+
                        (' bridge(long value) {return '+target+'(value);}\n' if argument else
                         ' bridge(void) {return factory();}\n')) if via_bridge else ''
                call=('bridge(x)' if via_bridge else target+'(x)') if argument else ('bridge()' if via_bridge else 'factory()')
                operation='saved=(long)'+call+';'
            source.write_text(('#define FACTORY static\n#include "factory.h"\n' if shared_header else
                               factory.replace('FACTORY',''))+table+'static long saved;\n'+bridge+
                              '__attribute__((noinline)) long '+name+
                              '(long x) {'+operation+'return '+
                              ('((method)saved)(x);}' if behavior=='pointer' else 'saved+x;}')+'\n')
            native=tmp_path/(name+'.o');original=tmp_path/(name+'-original.bc')
            record=tmp_path/(name+'.yaml');record.write_text('')
            # Retain the input before Native optimization discards the behavior
            # or the whole call without inlining the callee.
            subprocess.run(['clang-18','-O2','-g','-fno-pie','-emit-llvm','-Xclang',
                            '-disable-llvm-passes','-c',source,'-o',original],check=True)
            subprocess.run(['clang-18','-O2','-g','-fno-pie','-pg','-mfentry',
                            '-c',source,'-o',native],check=True)
            subprocess.run([objtool,'--mcount',native],check=True)
            body=source.read_text()
            replacement=factory.replace('return original;','return selected;').replace('return 7;','return 307;').replace('return value;','return value+300;')
            if shared_header:header.write_text(replacement)
            else:source.write_text(body.replace('return original;','return selected;').replace('return 7;','return 307;').replace('return value;','return value+300;'))
            unit=tmp_path/(name+'.bc')
            subprocess.run(['clang-18','-O2','-g','-emit-llvm','-Xclang','-disable-llvm-passes',
                            '-c',source,'-o',unit],check=True)
            units.append(unit);objects.append(native);records.extend([record,'--inline-input',record,original])
        stub=tmp_path/'entry.c';stub.write_text('void __fentry__(void) {}\n')
        subprocess.run(['clang-18','-c',stub,'-o',tmp_path/'entry.o'],check=True)
        subprocess.run(['ld.lld','-e','left',*objects,tmp_path/'entry.o','-o',tmp_path/'native'],check=True)
        subprocess.run(['llvm-link-18',*units,'-o',tmp_path/'source.bc'],check=True)
        catalog=json.loads(subprocess.check_output([os.environ['RT_LINK_UNITS_READER'],
            tmp_path/'source.bc',tmp_path/'native','--components',*records]))
        components={row['id']:row for row in catalog['components']}
        factories=[row for row in catalog['functions'] if row['source_name']=='factory']
        for name in (['left','right'] if shared_header else ['left']):
            row=next(row for row in factories if any(Path(d['unit']).name==name+'.c'
                     for d in row['native_definition_sources']+row['native_copy_sources']))
            assert name in row['native_copies']
            assert ({'left','right'}-{name}).isdisjoint(row['native_copies'])
            assert row['function'] in components['function:'+name]['members']
            assert components['function:'+name]['entry_bindings']==[dict(function=name,target=name)]
        if not shared_header:
            assert components['function:factory']['entry_bindings']==[dict(function='factory',target='factory')]


def test_erased_constant_body_keeps_its_native_result_holder(tmp_path):
    objtool=os.environ.get('RT_NATIVE_OBJTOOL')
    if not objtool:pytest.skip('set RT_NATIVE_OBJTOOL to the configured Linux objtool')
    source=tmp_path/'erased.c'
    source.write_text('static __attribute__((noinline)) long factory(void) {return 7;}\n'
                      '__attribute__((noinline)) long left(long x) {return factory()+x;}\n')
    subprocess.run(['clang-18','-O2','-g','-fno-pie','-emit-llvm','-Xclang',
                    '-disable-llvm-passes','-c',source,'-o',tmp_path/'original.bc'],check=True)
    subprocess.run(['clang-18','-O2','-g','-fno-pie','-pg','-mfentry',
                    '-c',source,'-o',tmp_path/'native.o'],check=True)
    subprocess.run([objtool,'--mcount',tmp_path/'native.o'],check=True)
    stub=tmp_path/'entry.c';stub.write_text('void __fentry__(void) {}\n')
    subprocess.run(['clang-18','-c',stub,'-o',tmp_path/'entry.o'],check=True)
    subprocess.run(['ld.lld','-e','left',tmp_path/'native.o',tmp_path/'entry.o','-o',tmp_path/'native'],check=True)
    source.write_text(source.read_text().replace('return 7;','return 307;'))
    subprocess.run(['clang-18','-O2','-g','-emit-llvm','-c',source,'-o',tmp_path/'source.bc'],check=True)
    assert 'factory' not in subprocess.check_output(['llvm-nm-18',tmp_path/'source.bc'],text=True)
    records=tmp_path/'records.yaml';records.write_text('')
    catalog=json.loads(subprocess.check_output([os.environ['RT_LINK_UNITS_READER'],
        tmp_path/'source.bc',tmp_path/'native','--components',records,
        '--inline-input',records,tmp_path/'original.bc']))
    factory=next(f for f in catalog['functions'] if f['source_name']=='factory')
    assert factory['origin']=='compiler_result_copy'
    assert factory['native_definitions']==[] and factory['native_copies']==['left']
    holder=next(c for c in catalog['components'] if c['id']=='function:left')
    assert factory['function'] in holder['source_functions']


@pytest.mark.parametrize("shared_header",[False,True])
@pytest.mark.parametrize("promoted",[False,True])
def test_ambiguous_native_names_stay_in_distinct_holders(tmp_path,shared_header,promoted):
    units=[];objects=[]
    header=tmp_path/'method.h'
    header.write_text('static __attribute__((noinline)) long method(long value) {return value+METHOD_DELTA;}\n')
    for name,delta in [('left',7),('right',11)]:
        source=tmp_path/(name+'.c')
        source.write_text(f'''
        static __attribute__((noinline)) long method(long value) {{return value+{delta};}}
        __attribute__((noinline)) long {name}(long value) {{return method(value);}}
        struct operations {{long (*run)(long);}};
        const struct operations {name}_methods={{method}};
        ''')
        if shared_header:
            body=f'static __attribute__((noinline)) long method(long value) {{return value+{delta};}}'
            source.write_text(source.read_text().replace(body,f'#define METHOD_DELTA {delta}\n#include \"method.h\"'))
        native=tmp_path/(name+'.o');unit=tmp_path/(name+'.bc')
        subprocess.run(['gcc','-O1','-g','-pg','-mfentry','-mrecord-mcount','-fno-pie',
                        '-c',source,'-o',native],check=True)
        subprocess.run(['clang-18','-O1','-g','-emit-llvm','-c',source,'-o',unit],check=True)
        units.append(unit);objects.append(native)
    stub=tmp_path/'entry.c';stub.write_text('void __fentry__(void) {}\n')
    subprocess.run(['clang-18','-c',stub,'-o',tmp_path/'entry.o'],check=True)
    subprocess.run(['ld.lld','-e','left',*objects,tmp_path/'entry.o','-o',tmp_path/'native'],check=True)
    subprocess.run(['llvm-link-18',*units,'-o',tmp_path/'source.bc'],check=True)
    if promoted:
        # LLVM extraction gives private definitions external linkage while
        # retaining their source-local debug identity and owning C unit.
        subprocess.run(['llvm-extract-18','--rfunc=.*','--rglob=.*',tmp_path/'source.bc',
                        '-o',tmp_path/'extracted.bc'],check=True)
        (tmp_path/'extracted.bc').replace(tmp_path/'source.bc')
    catalog=json.loads(subprocess.check_output([os.environ['RT_LINK_UNITS_READER'],
        tmp_path/'source.bc',tmp_path/'native','--components']))
    entries=[row for row in catalog['entries'] if row['symbol']=='method']
    assert len({row['address'] for row in entries})==2
    assert all(row['entry_kind']=='ftrace' and row['private_to_holders'] for row in entries)
    components={row['id']:row for row in catalog['components']}
    assert not any(key.startswith('function:method') for key in components)
    private=[]
    for name in ('left','right'):
        caller=components['function:'+name]
        assert caller['entry_bindings']==[dict(function=name,target=name)]
        member,=set(caller['members'])-{name};private.append(member)
        table=components['operations:'+name+'_methods']
        assert table['members']==[member] and table['entry_bindings']==[]
        assert table['bindings'][0]['function']==member
    assert private[0]!=private[1]


def test_native_private_convention_republishes_core_style_callers(tmp_path):
    objtool=os.environ.get('RT_NATIVE_OBJTOOL')
    if not objtool:pytest.skip('set RT_NATIVE_OBJTOOL to the configured Linux objtool')
    source=tmp_path/'private.c'
    source.write_text('''
    __attribute__((no_instrument_function)) void __fentry__(void) {}
    static __attribute__((noinline)) long private_method(long unused,long value)
    {return value+7;}
    __attribute__((noinline)) long public_caller(long value)
    {return private_method(value+100,value);}
    __attribute__((noinline)) long public_peer(long value)
    {return private_method(value+200,value)+1;}
    ''')
    subprocess.run(['clang-18','-O2','-g','-pg','-mfentry','-fno-pie',
                    '-c',source,'-o',tmp_path/'native.o'],check=True)
    # Linux's own metadata pass records the actual compiler fentry calls.
    subprocess.run([objtool,'--mcount',tmp_path/'native.o'],check=True)
    dwarf=subprocess.check_output(['llvm-dwarfdump-18','--name=private_method',
                                  tmp_path/'native.o'],text=True)
    assert 'DW_CC_nocall' in dwarf
    subprocess.run(['ld.lld','-e','public_caller',tmp_path/'native.o','-o',tmp_path/'native'],check=True)
    # The replacement uses a formal which the original Native body dropped.
    # Its holders retain the original call expressions and can supply it.
    source.write_text(source.read_text().replace('return value+7;','return value+unused+7;'))
    subprocess.run(['clang-18','-O2','-g','-emit-llvm','-c',source,'-o',tmp_path/'source.bc'],check=True)
    catalog=json.loads(subprocess.check_output([os.environ['RT_LINK_UNITS_READER'],
        tmp_path/'source.bc',tmp_path/'native','--components']))
    entries={row['symbol']:row for row in catalog['entries']}
    assert entries['private_method']['entry_kind']=='ftrace'
    assert entries['private_method']['private_to_holders']
    assert not entries['public_caller'].get('private_to_holders',False)
    components={row['id']:row for row in catalog['components']}
    assert 'function:private_method' not in components
    for name in ('public_caller','public_peer'):
        assert set(components['function:'+name]['members'])=={'private_method',name}
        assert components['function:'+name]['entry_bindings']==[dict(function=name,target=name)]


def test_private_module_entries_republish_their_holders(tmp_path):
    source=tmp_path/'private.c'
    source.write_text('''
    __attribute__((no_instrument_function)) void __fentry__(void) {}
    const char __this_module[]="module discovery context";
    static __attribute__((noinline)) long private_method(long unused,long value)
    {return value+7;}
    __attribute__((noinline)) long public_caller(long value)
    {return private_method(value+100,value);}
    __attribute__((noinline)) long public_peer(long value)
    {return private_method(value+200,value)+1;}
    static __attribute__((noinline)) long callback(long value) {return value+3;}
    struct operations {long (*run)(long);};
    const struct operations methods={callback};
    ''')
    subprocess.run(['gcc','-O1','-g','-pg','-mfentry','-mrecord-mcount','-fno-pie',
                    '-c',source,'-o',tmp_path/'native.o'],check=True)
    subprocess.run(['ld.lld','-e','public_caller',tmp_path/'native.o','-o',tmp_path/'native'],check=True)
    subprocess.run(['clang-18','-O1','-g','-emit-llvm','-c',source,'-o',tmp_path/'source.bc'],check=True)
    catalog=json.loads(subprocess.check_output([os.environ['RT_LINK_UNITS_READER'],
        tmp_path/'source.bc',tmp_path/'native','--components']))
    entries={row['symbol']:row for row in catalog['entries']}
    assert entries['private_method']['entry_kind']=='ftrace'
    assert entries['private_method']['private_to_holders']
    components={row['id']:row for row in catalog['components']}
    assert 'function:private_method' not in components
    assert 'function:callback' not in components
    for name in ('public_caller','public_peer'):
        caller=components['function:'+name]
        assert set(caller['members'])=={'private_method',name}
        assert caller['entry_bindings']==[dict(function=name,target=name)]
    holder=components['operations:methods']
    assert holder['members']==['callback'] and holder['entry_bindings']==[]
    assert holder['bindings'][0]['function']=='callback'


def test_module_ftrace_records_need_no_core_linker_bounds(tmp_path):
    source = tmp_path/'module.c'
    source.write_text('''
    __attribute__((no_instrument_function)) void __fentry__(void) {}
    __attribute__((noinline)) long method(long x) {return x+7;}
    struct operations {long (*run)(long);};
    const struct operations methods={method};
    ''')
    subprocess.run(['gcc','-O1','-g','-pg','-mfentry','-mrecord-mcount','-fno-pie',
                    '-c',source,'-o',tmp_path/'native.o'],check=True)
    subprocess.run(['clang-18','-O1','-g','-emit-llvm','-c',source,
                    '-o',tmp_path/'source.bc'],check=True)
    catalogs=[]
    for name,flags in [('module',[]),('core',[
            '--defsym=__start_mcount_loc=__start___mcount_loc',
            '--defsym=__stop_mcount_loc=__stop___mcount_loc'])]:
        native=tmp_path/name
        subprocess.run(['ld.lld','-e','method',*flags,tmp_path/'native.o','-o',native],check=True)
        catalog=json.loads(subprocess.check_output([os.environ['RT_LINK_UNITS_READER'],
            tmp_path/'source.bc',native,'--components']))
        entries={row['symbol']:row['entry_kind'] for row in catalog['entries']}
        assert entries['method']=='ftrace'
        component=next(c for c in catalog['components'] if c['id']=='function:method')
        assert component['members']==['method']
        assert component['entry_bindings']==[dict(function='method',target='method')]
        catalogs.append(entries)
    assert catalogs[0]==catalogs[1]


def test_per_view_change_keeps_only_needed_caller_paths(tmp_path):
    source=tmp_path/'paths.c'
    source.write_text("""
    __attribute__((no_instrument_function)) void __fentry__(void) {}
    __attribute__((noinline)) long changed(long x) {return x+7;}
    __attribute__((noinline)) long untouched(long x) {return x+80;}
    __attribute__((noinline)) long middle(long x) {return changed(x)+untouched(x);}
    __attribute__((noinline)) long left(long x) {return middle(x)+1;}
    __attribute__((noinline)) long right(long x) {return changed(x)+2;}
    struct ops {long (*call)(long);};
    const struct ops left_ops={left},right_ops={right};
    asm(".pushsection .export_symbol,\\\"a\\\"\\n.quad left\\n.popsection");
    """)
    # Stock fentry calls and their compiler records, without entry reservations
    # or added padding. The linked ELF is only the native discovery input.
    subprocess.run(['gcc','-O1','-g','-pg','-mfentry','-mrecord-mcount','-fno-pie',
                    '-c',source,'-o',tmp_path/'native.o'],check=True)
    subprocess.run(['ld.lld','-e','left',
                    '--defsym=__start_mcount_loc=__start___mcount_loc',
                    '--defsym=__stop_mcount_loc=__stop___mcount_loc',
                    tmp_path/'native.o','-o',tmp_path/'native'],check=True)
    subprocess.run(['clang-18','-O1','-g','-emit-llvm','-c',source,'-o',tmp_path/'source.bc'],check=True)
    command=[os.environ['RT_LINK_UNITS_READER'],tmp_path/'source.bc',tmp_path/'native','--components']
    original=json.loads(subprocess.check_output(command))
    assert {'function:changed','function:middle','function:left','function:right'} <= {
        c['id'] for c in original['components']}
    selected=json.loads(subprocess.check_output([*command,'--per-view-change','changed']))
    assert selected['binding_scope']=='per-view'
    holders={c['id']:c for c in selected['components']}
    assert set(holders)=={'operations:left_ops','operations:right_ops'}
    assert set(holders['operations:left_ops']['members'])=={'changed','middle','left'}
    assert set(holders['operations:right_ops']['members'])=={'changed','right'}
    assert holders['operations:left_ops']['imports']==['untouched']
    for holder in holders.values():
        assert holder['entry_bindings']==[]
        assert holder['bindings'] and holder['replaceable']


def test_callback_storage_does_not_make_its_readers_private_callers(tmp_path):
    source=tmp_path/'holders.c'
    source.write_text('''
    __attribute__((noinline,no_instrument_function)) static long callback(long x) {return x+7;}
    struct callbacks {long (*call)(long);};
    const struct callbacks methods __attribute__((used))={callback};
    __attribute__((noinline)) const struct callbacks *lookup(void) {return &methods;}
    __attribute__((noinline)) long direct(long x) {return callback(x);}
    #ifndef SOURCE_IR
    int main(void) {return lookup()->call(1)!=8 || direct(2)!=9;}
    #endif
    ''')
    flags=['clang-18','-g','-O1','-fno-inline']
    subprocess.run([*flags,'-fno-pie','-no-pie',source,'-o',tmp_path/'native'],check=True)
    subprocess.run([tmp_path/'native'],check=True)
    subprocess.run([*flags,'-DSOURCE_IR','-emit-llvm','-c',source,'-o',tmp_path/'source.bc'],check=True)
    catalog=json.loads(subprocess.check_output([os.environ['RT_LINK_UNITS_READER'],
        tmp_path/'source.bc',tmp_path/'native','--components']))
    components={c['id']:c for c in catalog['components']}
    assert components['function:lookup']['members']==['lookup']
    assert set(components['function:direct']['members'])=={'direct','callback'}
    assert components['operations:methods']['members']==['callback']
    assert [{k:b[k] for k in ('table','slot','function')}
            for b in components['operations:methods']['bindings']]==[
        dict(table='methods',slot='call',function='callback')]


def test_per_view_change_keeps_only_needed_missing_inline_holders(tmp_path):
    source=tmp_path/'holders.c'
    source.write_text('''
    __attribute__((always_inline)) static inline long shared(long x) {return x^37;}
    __attribute__((noinline)) long selected(long x) {return shared(x)+1;}
    #ifndef SOURCE_IR
    __attribute__((noinline)) long native_only(long x) {return shared(x)+3;}
    #endif
    struct ops {long (*run)(long);};
    const struct ops methods __attribute__((used))={selected};
    #ifndef SOURCE_IR
    int main(void) {return methods.run(7)!=35 || native_only(7)!=37;}
    #endif
    ''')
    flags=['clang-18','-g','-O2']
    subprocess.run([*flags,'-fno-pie','-no-pie',source,'-o',tmp_path/'native'],check=True)
    subprocess.run([tmp_path/'native'],check=True)
    subprocess.run([*flags,'-DSOURCE_IR','-emit-llvm','-c',source,'-o',tmp_path/'source.bc'],check=True)
    command=[os.environ['RT_LINK_UNITS_READER'],tmp_path/'source.bc',tmp_path/'native','--components']
    original=json.loads(subprocess.check_output(command))
    assert any(c['native_only_holders']==['native_only'] for c in original['components'])
    selected=json.loads(subprocess.check_output([*command,'--per-view-change','selected']))
    assert {c['id'] for c in selected['components']}=={'operations:methods'}
    assert selected['functions']==original['functions']
    # Changing the inline member itself still requires its missing holder.
    inline=next(f['function'] for f in original['functions'] if f['source_name']=='shared')
    needed=json.loads(subprocess.check_output([*command,'--per-view-change',inline]))
    assert any(c['native_only_holders']==['native_only'] for c in needed['components'])


def test_private_callbacks_follow_their_storage_holders(tmp_path):
    source = ROOT/'runtime/tests/minimal_components_source.c'
    flags = ['clang-18', '-g', '-O2', '-DPOINTER_HOLDERS']
    subprocess.run([*flags, '-fno-pie', '-no-pie', source,
                    '-o', tmp_path/'native'], check=True)
    subprocess.run([tmp_path/'native'], check=True)
    subprocess.run([*flags, '-DSOURCE_IR', '-emit-llvm', '-c', source,
                    '-o', tmp_path/'source.bc'], check=True)
    catalog = json.loads(subprocess.check_output([os.environ['RT_LINK_UNITS_READER'],
        tmp_path/'source.bc', tmp_path/'native', '--components']))
    by_root = {c['root_function']: c for c in catalog['components'] if c['kind']=='function'}
    assert set(by_root) == {'rt_min_a', 'rt_min_b', 'rt_min_c'}
    for root in ('rt_min_a', 'rt_min_b'):
        component = by_root[root]
        assert set(component['members']) == {root, 'rt_min_bridge', 'rt_min_noinstr'}
        assert component['entry_points'] == [root]
        assert component['entry_bindings'] == [dict(function=root,target=root)]
        assert not any(t['symbol']=='rt_min_held' for t in component['operations_tables'])
        assert component['replaceable']
        assert component['open_indirect_calls']
    assert by_root['rt_min_c']['members'] == ['rt_min_c']
    storage=next(c for c in catalog['components'] if c['id']=='operations:rt_min_held')
    assert set(storage['private_members'])=={'rt_min_bridge','rt_min_noinstr'}
    assert storage['entry_points']==['rt_min_bridge','rt_min_noinstr']
    assert storage['entry_bindings']==[]
    assert {t['symbol'] for t in storage['operations_tables']}=={'rt_min_held'}
    assert {c['id'] for c in catalog['components'] if 'rt_min_bridge' in c['members']}=={
        'function:rt_min_a','function:rt_min_b','operations:rt_min_held'}


def test_minimal_partition_and_single_component_object(tmp_path):
    source = ROOT/'runtime/tests/minimal_components_source.c'
    subprocess.run(['clang-18','-g','-O2','-fno-pie','-no-pie',source,
                    '-o',tmp_path/'native'],check=True)
    subprocess.run([tmp_path/'native'],check=True)
    subprocess.run(['clang-18','-g','-O2','-DSOURCE_IR','-emit-llvm','-c',source,
                    '-o',tmp_path/'source.bc'],check=True)
    catalog = json.loads(subprocess.check_output([os.environ['RT_LINK_UNITS_READER'],
        tmp_path/'source.bc',tmp_path/'native','--components']))
    components = catalog['components']
    joined = next(c for c in components if c['id'] == 'function:rt_min_a')
    peer = next(c for c in components if c['id'] == 'function:rt_min_b')
    separate = next(c for c in components if 'rt_min_c' in c['members'])
    assert len(components) == 3
    assert set(joined['members']) == {'rt_min_a','rt_min_bridge','rt_min_noinstr'}
    assert joined['entry_points'] == ['rt_min_a']
    assert peer['entry_points'] == ['rt_min_b']
    assert set(peer['members']) == {'rt_min_b','rt_min_bridge','rt_min_noinstr'}
    for component in components:
        assert set(component['members']) == {component['root_function'], *component['private_members']}
    assert not (set(joined['private_members']) & {'rt_min_b','rt_min_c'})
    assert joined['entry_bindings'] == [dict(function=n,target=n) for n in joined['entry_points']]
    assert joined['replaceable'] and not joined['unbound_entries']
    assert [{k:t[k] for k in ('symbol','type','path')} for t in joined['operations_tables']] == [
        dict(symbol='rt_min_operations',type='rt_min_table',path='')]
    # Binding metadata is extensible; retain the concrete field coordinates
    # alongside the source method and table identities.
    binding_fields = ('table', 'slot', 'function', 'bit_offset')
    assert [{k:b[k] for k in binding_fields} for b in joined['bindings']] == [
        dict(table='rt_min_operations',slot='first',function='rt_min_a',bit_offset=0)]
    assert [{k:b[k] for k in binding_fields} for b in peer['bindings']] == [
        dict(table='rt_min_operations',slot='second',function='rt_min_b',bit_offset=64)]
    assert any(name.endswith(':rt_min_inline') for name in joined['source_functions'])
    assert separate['members'] == separate['entry_points'] == ['rt_min_c']
    assert separate['replaceable']
    # A surviving inline holder missing from the BPF module must not disappear
    # from the replacement obligation.
    subprocess.run(['clang-18','-g','-O2','-fno-pie','-no-pie','-DNATIVE_INLINE_HOLDER',
                    source,'-o',tmp_path/'native-holder'],check=True)
    incomplete = json.loads(subprocess.check_output([os.environ['RT_LINK_UNITS_READER'],
        tmp_path/'source.bc',tmp_path/'native-holder','--components']))
    holder = next(c for c in incomplete['components'] if c['native_only_holders'])
    assert holder['native_only_holders'] == ['rt_min_native_holder']
    assert not holder['replaceable']
    assert 'rt_min_native_holder' in holder['members']
    assert 'rt_min_native_holder' in holder['entry_points']
    assert all(c['replaceable'] for c in incomplete['components'] if not c['native_only_holders'])
    subprocess.run(['clang-18','-g','-O2','-target','bpf' ,'-emit-llvm',
        '-I'+str(ROOT/'kernel/tools/include/uapi'),'-I'+str(ROOT/'kernel/tools/lib'),
        '-I/usr/include/x86_64-linux-gnu','-c',ROOT/'runtime/tests/minimal_components.bpf.c',
        '-o',tmp_path/'input.bc'],check=True)
    ComponentVersion.build(joined,tmp_path/'input.bc',work=tmp_path/'package',out=tmp_path/'component.o')
    ir = subprocess.check_output(['llvm-dis-18',tmp_path/'package/component.bc','-o','-'],text=True)
    definitions = [line for line in ir.splitlines() if line.startswith('define ')]
    assert len(definitions) == 4
    assert all('rt_min_c' not in line and 'rt_min_b(' not in line and '@third(' not in line for line in definitions)
    assert all('.noinstr.text' not in line for line in definitions)
    assert sum('section "component/' in line for line in definitions) == 1

    # Final native labels can differ while source declaration identities stay
    # unchanged. Keep the source members and bind the actual native symbols.
    subprocess.run(['clang-18','-g','-O2','-fno-pie','-no-pie','-DNATIVE_ENTRY_NAMES',
                    source,'-o',tmp_path/'native-names'],check=True)
    named = json.loads(subprocess.check_output([os.environ['RT_LINK_UNITS_READER'],
        tmp_path/'source.bc',tmp_path/'native-names','--components']))
    named = next(c for c in named['components'] if c['id'] == 'function:rt_min_a')
    assert named['entry_bindings'] == [dict(function='rt_min_a',target='rt_min_native_a')]
    ComponentVersion.build(named,tmp_path/'input.bc',work=tmp_path/'named',out=tmp_path/'named.o')
    with ComponentVersion(named,tmp_path/'named.o') as version:
        assert len(version.programs()) == 1
        assert version.verification()['global_members'] == 3

    with ComponentVersion(joined,tmp_path/'component.o') as version:
        assert version.tables() == [dict(name='rt_min_operations',fd=-1)]
        assert version.verification()['global_members'] == 3

    with pytest.raises(subprocess.CalledProcessError):
        ComponentVersion.build(holder,tmp_path/'input.bc',
                               work=tmp_path/'incomplete',out=tmp_path/'incomplete.o')


@pytest.mark.parametrize('union',[False,True])
def test_unpatchable_methods_get_automatic_nested_table_bindings(tmp_path,union):
    source = ROOT/'runtime/tests/generated_operations.bpf.c'
    flags = ['clang-18','-g','-O2','-DSOURCE_DISCOVERY','-DSOURCE_TABLE','-DSOURCE_NESTED_TABLE',
             '-I'+str(ROOT/'kernel/tools/include/uapi'),'-I'+str(ROOT/'kernel/tools/lib'),
             '-I/usr/include/x86_64-linux-gnu']
    if union:flags.append('-DSOURCE_UNION_TABLE')
    subprocess.run([*flags,'-DSOURCE_NATIVE','-fno-pie','-no-pie',source,'-o',tmp_path/'native'],check=True)
    subprocess.run([tmp_path/'native'],check=True)
    subprocess.run([*flags,'-target','bpf','-emit-llvm','-c',source,'-o',tmp_path/'source.bc'],check=True)
    catalog=json.loads(subprocess.check_output([os.environ['RT_LINK_UNITS_READER'],
        tmp_path/'source.bc',tmp_path/'native','--components']))
    component=next(c for c in catalog['components'] if c['id']=='operations:v_ops_callbacks')
    assert component['entry_points']==['v_ops_other','v_ops_step']
    assert component['entry_bindings']==[]
    assert set(component['private_members'])=={'v_ops_step','v_ops_other'}
    assert component['replaceable'] and not component['unbound_entries']
    for name,field in [('v_ops_step','step'),('v_ops_other','other')]:
        views=['@1.'+view for view in ('a_incompatible','aliases','methods','z_incompatible')] if union else ['methods']
        assert {b['slot'] for b in component['bindings'] if b['function']==name}=={
            f'[{i}].{view}[{j}].{field}' for view in views for i in (0,1) for j in (0,1)}
    assert {t['symbol'] for t in component['operations_tables']}=={'v_ops_callbacks'}


def test_dynamic_callback_stores_keep_the_private_holder_closure(tmp_path):
    from runtime.link.components import Components
    from runtime.link.image_source import compile_components
    from tests.toolchain import build
    source=ROOT/'runtime/tests/generated_operations.bpf.c'
    flags=['clang-18','-O2','-g','-DSOURCE_DYNAMIC_HOLDER','-DSOURCE_DISCOVERY',
           '-I'+str(ROOT/'kernel/tools/include/uapi'),'-I'+str(ROOT/'kernel/tools/lib'),
           '-I/usr/include/x86_64-linux-gnu']
    subprocess.run([*flags,'-DSOURCE_NATIVE','-fno-pie','-no-pie',source,'-o',tmp_path/'native'],check=True)
    subprocess.run([tmp_path/'native'],check=True)
    subprocess.run([*flags,'-target','bpf','-emit-llvm','-c',source,'-o',tmp_path/'source.bc'],check=True)
    catalog=Components(json.loads(subprocess.check_output([os.environ['RT_LINK_UNITS_READER'],
        tmp_path/'source.bc',tmp_path/'native','--components'])))
    holder=catalog.get('function:v_ops_initialize')
    assert holder['entry_points']==['v_ops_initialize']
    assert set(holder['private_members'])=={'v_ops_step','v_ops_other'}
    assert holder['bindings']==[] and holder['operations_tables']==[]
    entries,native=compile_components(catalog,tmp_path/'source.bc',tmp_path/'image',
        changed_members=['v_ops_step'],extractor=build('whole_kernel/trusted_component.cpp'),
        lowering=['opt-18','-passes=verify','{input}','-o','{output}'],
        storage=['opt-18','-passes=verify','{input}','-o','{output}'],
        driver=build('whole_kernel/batch_driver.cpp'),packager=build('component_link/native_component.cpp'), codegen='llc-18')
    assert [e['target'] for e in entries]==['v_ops_initialize'] and not native


@pytest.mark.parametrize('native_flags',[[],['-gdwarf-4']])
@pytest.mark.parametrize('methods',[False,True,'swap'])
def test_static_table_bindings_follow_native_source_storage(tmp_path,native_flags,methods):
    source=ROOT/'runtime/tests/generated_operations.bpf.c'
    flags=['clang-18','-O2','-g','-DSOURCE_DISCOVERY','-DSOURCE_TABLE','-DSOURCE_NESTED_TABLE',
           '-DSOURCE_LOCAL_TABLE','-I'+str(ROOT/'kernel/tools/include/uapi'),
           '-I'+str(ROOT/'kernel/tools/lib'),'-I/usr/include/x86_64-linux-gnu']
    names=['-DSOURCE_NATIVE_METHOD_NAMES'] if methods else []
    if methods=='swap':names.append('-DSOURCE_NATIVE_METHOD_SWAP')
    subprocess.run([*flags,*native_flags,*names,'-DSOURCE_NATIVE','-DSOURCE_NATIVE_TABLE_NAMES',
                    '-fno-pie','-no-pie',source,'-o',tmp_path/'native'],check=True)
    subprocess.run([tmp_path/'native'],check=True)
    subprocess.run([*flags,'-target','bpf','-emit-llvm','-c',source,
                    '-o',tmp_path/'source.bc'],check=True)
    catalog=json.loads(subprocess.check_output([os.environ['RT_LINK_UNITS_READER'],
        tmp_path/'source.bc',tmp_path/'native','--components']))
    table=next(c for c in catalog['components'] if c['id']=='operations:v_ops_callbacks')
    assert table['entry_bindings']==[]
    assert set(table['private_members'])=={'v_ops_step','v_ops_other'}
    assert {b['table'] for b in table['bindings']}=={'v_ops_native_callbacks'}
    assert {t['symbol'] for t in table['operations_tables']}=={'v_ops_native_callbacks'}
    assert table['replaceable'] and not table['unbound_entries']
    assert table['callable_bindings']==[
        dict(function='v_ops_'+name,target='v_ops_'+('step' if name=='other' else 'other')
             if methods=='swap' else ('v_ops_native_' if methods else 'v_ops_')+name)
        for name in ('other','step')]


@pytest.mark.parametrize('debug_flags', [[], ['-gdwarf-4']])
@pytest.mark.parametrize('promoted', [False, True])
def test_same_named_native_tables_keep_their_storage_coordinates(tmp_path, debug_flags, promoted):
    sources=[]
    for suffix in ('left','right'):
        source=tmp_path/(suffix+'.c')
        source.write_text(f'''
        struct callbacks {{long (*call)(long);}};
        __attribute__((noinline)) static long {suffix}(long x) {{return x+7;}}
        static const struct callbacks methods={{{suffix}}};
        const struct callbacks *{suffix}_holder(void) {{return &methods;}}
        ''')
        sources.append(source)
        subprocess.run(['clang-18','-O1','-g',*debug_flags,'-fno-pie','-c',source,
                        '-o',tmp_path/(suffix+'.o')],check=True)
        subprocess.run(['clang-18','-O1','-g','-emit-llvm','-c',source,
                        '-o',tmp_path/(suffix+'.bc')],check=True)
    subprocess.run(['ld.lld','-e','left_holder',tmp_path/'left.o',tmp_path/'right.o',
                    '-o',tmp_path/'native'],check=True)
    subprocess.run(['llvm-link-18',tmp_path/'left.bc',tmp_path/'right.bc',
                    '-o',tmp_path/'source.bc'],check=True)
    if promoted:
        subprocess.run(['llvm-extract-18','--rfunc=.*','--rglob=.*',tmp_path/'source.bc',
                        '-o',tmp_path/'extracted.bc'],check=True)
        (tmp_path/'extracted.bc').replace(tmp_path/'source.bc')
    catalog=json.loads(subprocess.check_output([os.environ['RT_LINK_UNITS_READER'],
        tmp_path/'source.bc',tmp_path/'native','--components']))
    holders=[c for c in catalog['components'] if c['kind']=='operations']
    tables=[t for c in holders for t in c['operations_tables']]
    assert {t['symbol'] for t in tables}=={'methods'}
    assert {t['marker'] for t in tables}=={'methods','methods.1'}
    assert len({(t['native_section'],t['native_offset']) for t in tables})==len(tables)==2
    for holder in holders:
        table,=holder['operations_tables'];binding,=holder['bindings']
        for key in ('marker','native_section','native_offset'):
            assert binding[key]==table[key]
    if not debug_flags:
        for source in sources:
            subprocess.run(['clang-18','-target','bpf','-O1','-g','-emit-llvm','-c',source,
                            '-o',source.with_suffix('.bpf.bc')],check=True)
        subprocess.run(['llvm-link-18',*[s.with_suffix('.bpf.bc') for s in sources],
                        '-o',tmp_path/'input.bc'],check=True)
        from runtime.link.components import Components
        from runtime.link.image_source import compile_components
        from tests.toolchain import build
        entries,native=compile_components(Components(catalog),tmp_path/'input.bc',tmp_path/'image',
            changed_members=['left','right'],extractor=build('whole_kernel/trusted_component.cpp'),
            lowering=['opt-18','-passes=verify','{input}','-o','{output}'],
            storage=['opt-18','-passes=verify','{input}','-o','{output}'],
            driver=build('whole_kernel/batch_driver.cpp'),packager=build('component_link/native_component.cpp'), codegen='llc-18')
        assert not native
        by_component={c['id']:c for c in holders}
        assert {e['component_id'] for e in entries}==set(by_component)
        for entry in entries:
            holder=by_component[entry['component_id']]
            assert entry['operations_bindings']==holder['bindings']
            with ComponentVersion(holder,entry['object']) as version:
                assert version.tables()==[dict(name='methods',fd=-1)]


@pytest.mark.parametrize('seed',[False,True])
def test_configured_caller_intake_reaches_holders_without_importing_callees(tmp_path,seed):
    from runtime.link.components import Components
    from runtime.tests.test_source_names import configured_archive
    import shutil
    build,source,members=configured_archive(tmp_path,{
        'helper':'#include "common.h"\nextern long unchanged(long);long helper(long x){return unchanged(x)+common(x)+7;}',
        'middle':'extern long helper(long);long middle(long x){return helper(x)+1;}',
        'holder':'extern long middle(long);long outer(long x){return middle(x)+2;} struct ops {long (*call)(long);};const struct ops methods={outer};',
        'callee':'#include "common.h"\nlong unchanged(long x){return common(x)+80;}',
    },headers={'common.h':'__attribute__((always_inline)) static inline long common(long x){return x^123;}\n'})
    image=tmp_path/'native'
    subprocess.run(['ld.lld','-e','outer',*[build/p for p in members],'-o',image],check=True)
    supplied=None
    selected=source
    if seed:
        # A supplied version must survive adding its original callers, even
        # when current source paths differ from the Native debug identities.
        text=(source/'helper.c').read_text().replace('+7','+700')
        (source/'helper.c').write_text(text)
        supplied=tmp_path/'seed.bc'
        subprocess.run(['clang-18','-O1','-g','-fno-inline','-emit-llvm','-c',source/'helper.c','-o',supplied],check=True)
        selected=tmp_path/'selected';shutil.copytree(source,selected)
    catalog=Components.discover(supplied,image,work=tmp_path/'intake',
        changed_members=['helper'],build=build,source_tree=selected,
        reader=os.environ['RT_LINK_UNITS_READER']).catalog
    holder=next(c for c in catalog['components'] if c['id']=='operations:methods')
    assert set(holder['members'])=={'helper','middle','outer'}
    assert holder['imports']==['unchanged'] and not holder['entry_bindings']
    units={Path(row['source']).name for row in catalog['source_inputs']}
    assert units==({'middle.c','holder.c'} if seed else {'helper.c','middle.c','holder.c'})
    ir=subprocess.check_output(['llvm-dis-18',catalog['source_ir'],'-o','-'],text=True)
    assert (', 700' in ir) == seed
    assert 'define dso_local i64 @unchanged' not in ir


@pytest.mark.parametrize('inline_change',[False,True])
def test_configured_callers_keep_same_named_native_owners_in_their_units(tmp_path,inline_change):
    from runtime.link.components import Components
    from runtime.tests.test_source_names import configured_archive
    build,source,members=configured_archive(tmp_path,{
        unit:'#include "shared.h"\n'
             '__attribute__((noinline)) static long helper(long x){return shared(x)+'+str(value)+';}\n'
             'struct ops {long (*call)(long);};const struct ops '+unit+'_ops={helper};\n'
        for unit,value in [('first',11),('second',99)]
    },headers={'shared.h':'__attribute__((always_inline)) static inline long shared(long x){return x^37;}\n'})
    image=tmp_path/'native'
    subprocess.run(['ld.lld','-e','0',*[build/p for p in members],'-o',image],check=True)
    seed=tmp_path/'seed.bc'
    subprocess.run(['clang-18','-O1','-g','-fno-inline','-emit-llvm','-c',source/'first.c','-o',seed],check=True)
    command=[os.environ['RT_LINK_UNITS_READER'],seed,image,'--components']
    original=json.loads(subprocess.check_output(command))
    helper=next(f for f in original['functions'] if f['function']=='helper')
    shared=next(f for f in original['functions'] if f['source_name']=='shared')
    assert {Path(row['unit']).name for row in helper['native_definition_sources']}=={'first.c'}
    assert {Path(row['unit']).name for row in shared['native_copy_sources']}=={'first.c','second.c'}
    assert all(row['source_function']=='helper' for row in shared['native_copy_sources'])
    changed=shared['function'] if inline_change else 'helper'
    catalog=Components.discover(seed,image,work=tmp_path/'intake',changed_members=[changed],
        build=build,source_tree=source,reader=os.environ['RT_LINK_UNITS_READER']).catalog
    units={Path(row['source']).name for row in catalog['source_inputs']}
    assert units==({'second.c'} if inline_change else set())
    holders={c['id'] for c in catalog['components'] if c['kind']=='operations'}
    assert holders==({'operations:first_ops','operations:second_ops'} if inline_change else {'operations:first_ops'})
    ir=subprocess.check_output(['llvm-dis-18',catalog['source_ir'],'-o','-'],text=True)
    assert (', 99' in ir)==inline_change


@pytest.mark.parametrize('integer_initializer', [False, True])
def test_union_integer_callback_initializers_keep_the_same_holders(tmp_path, integer_initializer):
    source=tmp_path/'callbacks.c'
    source.write_text('''
    typedef long (*method)(long);
    __attribute__((noinline)) long first(long x) {return x+7;}
    __attribute__((noinline)) long second(long x) {return x+9;}
    union methods {struct {method first,second;} callbacks;unsigned long words[2];};
    const union methods methods __attribute__((used))={
    #ifdef INTEGER_INITIALIZER
      .words={(unsigned long)first,(unsigned long)second}
    #else
      .callbacks={first,second}
    #endif
    };
    #ifndef SOURCE_IR
    int main(void) {return methods.callbacks.first(7)!=14 || methods.callbacks.second(7)!=16;}
    #endif
    ''')
    flags=['clang-18','-O1','-g',*(['-DINTEGER_INITIALIZER'] if integer_initializer else [])]
    subprocess.run([*flags,'-fno-pie','-no-pie',source,'-o',tmp_path/'native'],check=True)
    subprocess.run([tmp_path/'native'],check=True)
    subprocess.run([*flags,'-DSOURCE_IR','-emit-llvm','-c',source,'-o',tmp_path/'source.bc'],check=True)
    ir=subprocess.check_output(['llvm-dis-18',tmp_path/'source.bc','-o','-'],text=True)
    assert ('ptrtoint (ptr @first to i64)' in ir)==integer_initializer
    catalog=json.loads(subprocess.check_output([os.environ['RT_LINK_UNITS_READER'],
        tmp_path/'source.bc',tmp_path/'native','--components','--per-view-change','first']))
    holder=next(c for c in catalog['components'] if c['id']=='operations:methods')
    assert holder['members']==holder['entry_points']==['first']
    assert not holder['entry_bindings'] and holder['replaceable']
    assert [{key:binding[key] for key in ('table','slot','function','bit_offset')}
            for binding in holder['bindings']]==[
        dict(table='methods',slot='callbacks.first',function='first',bit_offset=0)]


def test_untyped_integer_addresses_keep_their_original_caller_holders(tmp_path):
    source=tmp_path/'addresses.c'
    source.write_text('''
    typedef long (*method)(long);
    __attribute__((noinline)) static long member(long x) {return x+7;}
    static const unsigned long address __attribute__((used))=(unsigned long)member;
    __attribute__((noinline)) long caller(long x) {
      return ((method)*(volatile const unsigned long *)&address)(x);
    }
    #ifndef SOURCE_IR
    int main(void) {return caller(7)!=14;}
    #endif
    ''')
    flags=['clang-18','-O1','-g']
    subprocess.run([*flags,'-fno-pie','-no-pie',source,'-o',tmp_path/'native'],check=True)
    subprocess.run([tmp_path/'native'],check=True)
    subprocess.run([*flags,'-DSOURCE_IR','-emit-llvm','-c',source,'-o',tmp_path/'source.bc'],check=True)
    catalog=json.loads(subprocess.check_output([os.environ['RT_LINK_UNITS_READER'],
        tmp_path/'source.bc',tmp_path/'native','--components','--per-view-change','member']))
    assert not any(c['kind']=='operations' for c in catalog['components'])
    caller=next(c for c in catalog['components'] if c['id']=='function:caller')
    assert caller['private_members']==['member']


@pytest.mark.parametrize('flexible', [False, True])
def test_flexible_callback_initializers_use_the_allocated_storage(tmp_path, flexible):
    source=tmp_path/'callbacks.c'
    source.write_text('''
    typedef long (*method)(long);
    __attribute__((noinline)) long first(long x) {return x+7;}
    __attribute__((noinline)) long second(long x) {return x+9;}
    struct pair {method first,second;};
    struct holder {unsigned long tag;struct pair methods[
    #ifndef FLEXIBLE
      2
    #endif
    ];};
    const struct holder methods __attribute__((used))={11,{{first,second},{second,first}}};
    #ifndef SOURCE_IR
    int main(void) {return methods.methods[0].first(7)!=14 || methods.methods[1].first(7)!=16;}
    #endif
    ''')
    flags=['clang-18','-O1','-g',*(['-DFLEXIBLE'] if flexible else [])]
    subprocess.run([*flags,'-fno-pie','-no-pie',source,'-o',tmp_path/'native'],check=True)
    subprocess.run([tmp_path/'native'],check=True)
    subprocess.run([*flags,'-DSOURCE_IR','-emit-llvm','-c',source,'-o',tmp_path/'source.bc'],check=True)
    catalog=json.loads(subprocess.check_output([os.environ['RT_LINK_UNITS_READER'],
        tmp_path/'source.bc',tmp_path/'native','--components','--per-view-change','first']))
    holder=next(c for c in catalog['components'] if c['id']=='operations:methods')
    assert holder['members']==holder['entry_points']==['first']
    assert holder['replaceable'] and not holder['entry_bindings']
    assert {(b['slot'],b['bit_offset']) for b in holder['bindings']}=={
        ('methods[0].first',64),('methods[1].second',256)}


@pytest.mark.parametrize('zero_length', [False, True])
def test_embedded_flexible_members_do_not_claim_later_callback_fields(tmp_path, zero_length):
    source=tmp_path/'embedded.c'
    source.write_text('''
    typedef long (*method)(long);
    __attribute__((noinline)) long first(long x) {return x+7;}
    struct inner {unsigned long tag;method callbacks[
    #ifdef ZERO_LENGTH
      0
    #endif
    ];};
    struct holder {struct inner embedded;method trailing;};
    const struct holder methods __attribute__((used))={{11},first};
    #ifndef SOURCE_IR
    int main(void) {return methods.trailing(7)!=14;}
    #endif
    ''')
    flags=['clang-18','-O1','-g','-Wno-gnu-variable-sized-type-not-at-end',
           *(['-DZERO_LENGTH'] if zero_length else [])]
    subprocess.run([*flags,'-fno-pie','-no-pie',source,'-o',tmp_path/'native'],check=True)
    subprocess.run([tmp_path/'native'],check=True)
    subprocess.run([*flags,'-DSOURCE_IR','-emit-llvm','-c',source,'-o',tmp_path/'source.bc'],check=True)
    catalog=json.loads(subprocess.check_output([os.environ['RT_LINK_UNITS_READER'],
        tmp_path/'source.bc',tmp_path/'native','--components','--per-view-change','first']))
    holder=next(c for c in catalog['components'] if c['id']=='operations:methods')
    assert [b['slot'] for b in holder['bindings']]==['trailing']


def test_zero_length_callback_views_use_only_their_holder_allocation(tmp_path):
    source=tmp_path/'zero.c'
    source.write_text('''
    typedef long (*method)(long);
    __attribute__((noinline)) long first(long x) {return x+7;}
    __attribute__((noinline)) long second(long x) {return x+9;}
    struct pair {method first,second;};
    struct holder {unsigned long tag;union {
      struct pair methods[2];struct pair zero[0];
    };};
    const struct holder methods __attribute__((used))={
      .tag=11,.methods={{first,second},{second,first}}};
    #ifndef SOURCE_IR
    int main(void) {return methods.zero[0].first(7)!=14 || methods.zero[1].first(7)!=16;}
    #endif
    ''')
    flags=['clang-18','-O1','-g']
    subprocess.run([*flags,'-fno-pie','-no-pie',source,'-o',tmp_path/'native'],check=True)
    subprocess.run([tmp_path/'native'],check=True)
    subprocess.run([*flags,'-DSOURCE_IR','-emit-llvm','-c',source,'-o',tmp_path/'source.bc'],check=True)
    catalog=json.loads(subprocess.check_output([os.environ['RT_LINK_UNITS_READER'],
        tmp_path/'source.bc',tmp_path/'native','--components','--per-view-change','first']))
    holder=next(c for c in catalog['components'] if c['id']=='operations:methods')
    assert holder['members']==holder['entry_points']==['first']
    assert holder['replaceable'] and not holder['entry_bindings']
    assert {(b['slot'],b['bit_offset']) for b in holder['bindings']}=={
        ('@1.methods[0].first',64),('@1.methods[1].second',256),
        ('@1.zero[0].first',64),('@1.zero[1].second',256)}
