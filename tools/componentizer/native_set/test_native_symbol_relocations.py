"""Missing native type descriptions become symbol relocations, never copies."""
import json
import os
import re
import subprocess
import struct

import pytest
from tests.toolchain import build


@pytest.mark.parametrize('case', ['missing-description', 'layout', 'missing-symbol', 'alias', 'unused-alias', 'no-debug', 'anonymous-pool'])
def test_native_symbol_relocations(tmp_path, case):
    def run(label, argv, env=None):
        result = subprocess.run(list(map(str, argv)), capture_output=True, env=env)
        (tmp_path/(label+'.log')).write_bytes(result.stdout+result.stderr)
        result.check_returncode()
        return result.stdout.decode()

    native = tmp_path/'native.c'
    native.write_text('unsigned marker;\n' + ('unsigned word=17;\n' if case == 'layout' else
        'asm(".data\\n.globl word\\n.type word,@object\\nword: .quad 17\\n.size word,8\\n");\n'
        if case != 'missing-symbol' else '') + 'int main(void){return marker;}\n')
    run('native', ['clang-18','-g','-O0','-no-pie',native,'-o',tmp_path/'native'])
    run('btf', ['pahole','-J',tmp_path/'native'])
    source = 'unsigned long word=999;\n'
    if case in ['alias', 'unused-alias']:
        source += 'extern unsigned long alternate __attribute__((alias("word")));\n'
    if case == 'missing-symbol':
        source += 'extern unsigned long optional __attribute__((weak));\nunsigned long maybe(void){return &optional ? optional : 0;}\n'
    source += 'unsigned long reader(unsigned long x){return '+('alternate' if case == 'alias' else 'word')+'^x;}\n'
    if case == 'anonymous-pool':
        source += 'unsigned char literal(unsigned x){return ((volatile unsigned char *)"native storage")[x%14];}\n'
    (tmp_path/'source.c').write_text(source)
    run('source', ['clang-18','-g0' if case == 'no-debug' else '-g','-O0','-target','bpf',
        '-emit-llvm','-c',tmp_path/'source.c','-o',tmp_path/'source.bc'])
    plugin = build('native_set/kernel_global_storage_pass.cpp', plugin=True)
    result = json.loads(run('bind', ['opt-18','-load-pass-plugin='+str(plugin),
        '-passes=ebpfos-native-kernel-globals,verify',tmp_path/'source.bc','-o',tmp_path/'bound.bc'],
        env={**os.environ,'EBPFOS_NATIVE_IMAGE':str(tmp_path/'native')}))
    symbol = 'alternate' if case == 'alias' else 'word'
    assert any(row.get('symbol') == symbol and row['status'] == 'native symbol relocation'
        for row in result['bindings'])
    after = run('ir',['llvm-dis-18',tmp_path/'bound.bc','-o','-'])
    line = next(line for line in after.splitlines() if line.startswith('@'+symbol+' ='))
    assert 'external' in line and 'section ".ksyms"' in line and '999' not in line
    assert 'arg:trusted' not in after and 'arg:nonnull' not in after
    if case == 'alias':
        # llvm-diff treats an alias and an external VAR as different operand
        # kinds even when both name exactly the same native symbol.
        before = run('source-ir',['llvm-dis-18',tmp_path/'source.bc','-o','-'])
        def body(text):
            function = text[text.index('define '):].split('\n}',1)[0]
            function = '\n'.join(line for line in function.splitlines() if 'llvm.dbg.' not in line and '#dbg_' not in line)
            return re.sub(r',? !dbg ![0-9]+', '', function)
        assert body(before) == body(after)
    else:
        run('unchanged',['llvm-diff-18',tmp_path/'source.bc',tmp_path/'bound.bc','reader'])
    run('codegen',['llc-18','-march=bpf','-filetype=obj',tmp_path/'bound.bc','-o',tmp_path/'program.o'])
    relocations = run('relocations',['llvm-readelf-18','-r',tmp_path/'program.o'])
    assert symbol in relocations and 'R_BPF_64_64' in relocations
    if case == 'anonymous-pool':
        assert '@.str = external' in after and '.str' in relocations
    if case == 'missing-symbol':
        symbols = run('symbols',['llvm-readelf-18','-s',tmp_path/'program.o'])
        assert any('WEAK' in line and line.split()[-1:] == ['optional'] for line in symbols.splitlines())
    run('repeat',['opt-18','-load-pass-plugin='+str(plugin),
        '-passes=ebpfos-native-kernel-globals,verify',tmp_path/'bound.bc','-o',tmp_path/'repeat.bc'],
        env={**os.environ,'EBPFOS_NATIVE_IMAGE':str(tmp_path/'native')})
    run('repeat-identical',['llvm-diff-18',tmp_path/'bound.bc',tmp_path/'repeat.bc'])

    if case == 'no-debug':
        # A retained fallback can acquire a typed view only from its original
        # source witness and a complete matching allocation in the new image.
        target = tmp_path/'target-native'
        assembly='.globl visible\n.set visible,target\n.type visible,@notype\n.size visible,0\n'
        (tmp_path/'target.c').write_text('unsigned long target=17;\n__asm__('+json.dumps(assembly)+');\nint main(void){return 0;}\n')
        run('target-native',['clang-18','-O0','-g','-no-pie',tmp_path/'target.c','-o',target])
        vocabulary = build('native_set/test_runtime_capture_storage.cpp')
        run('target-types',[vocabulary,target,'unsigned',tmp_path/'target.btf'])
        image = tmp_path/'target-image'
        run('target-image',['llvm-objcopy-18','--add-section=.BTF='+str(tmp_path/'target.btf'),target,image])
        for label,kind,debug,annotation,expected in [
            ('retained','unsigned long','-g','',True),
            ('missing-source','unsigned long','-g0','',False),
            ('wrong-width','unsigned','-g','',False),
            ('pointer-bits','unsigned long *','-g','',False),
            ('variable-contract','unsigned long','-g',' __attribute__((btf_decl_tag("storage:optional")))',False)]:
            folder=tmp_path/label;folder.mkdir()
            (folder/'source.c').write_text(kind+' target'+annotation+'=0; unsigned long reader(void){return (unsigned long)target;}\n')
            run(label+'-source',['clang-18',debug,'-O0','-target','bpf','-emit-llvm','-c',folder/'source.c','-o',folder/'source.bc'])
            run(label+'-fallback',['opt-18','-load-pass-plugin='+str(plugin),'-passes=ebpfos-native-kernel-globals,verify',folder/'source.bc','-o',folder/'fallback.bc'],
                env={**os.environ,'EBPFOS_NATIVE_IMAGE':str(tmp_path/'native')})
            rebound=json.loads(run(label+'-rebind',['opt-18','-load-pass-plugin='+str(plugin),'-passes=ebpfos-native-kernel-globals,verify',folder/'fallback.bc','-o',folder/'bound.bc'],
                env={**os.environ,'EBPFOS_NATIVE_IMAGE':str(image)}))
            typed=any(row.get('symbol')=='target' and row['status']=='typed kernel symbol' for row in rebound['bindings'])
            assert typed==expected,(label,rebound)
            run(label+'-unchanged',['llvm-diff-18',folder/'fallback.bc',folder/'bound.bc','reader'])
            run(label+'-codegen',['llc-18','-march=bpf','-filetype=obj',folder/'bound.bc','-o',folder/'program.o'])
            run(label+'-again',['opt-18','-load-pass-plugin='+str(plugin),'-passes=ebpfos-native-kernel-globals,verify',folder/'bound.bc','-o',folder/'again.bc'],
                env={**os.environ,'EBPFOS_NATIVE_IMAGE':str(image)})
            run(label+'-idempotent',['llvm-diff-18',folder/'bound.bc',folder/'again.bc'])


        # A source-less linker name can describe only complete integer reads
        # of its sole native backing allocation, never a pointer or writer.
        run('pointer-target-types',[vocabulary,target,'pointer',tmp_path/'pointer-target.btf'])
        pointer_image=tmp_path/'pointer-image'
        run('pointer-target-image',['llvm-objcopy-18','--add-section=.BTF='+str(tmp_path/'pointer-target.btf'),target,pointer_image])
        for label,kind,body,expected in [
            ('alias-read','unsigned long','return visible;',True),
            ('alias-volatile','volatile unsigned long','return visible;',True),
            ('alias-partial','unsigned long','return *(unsigned char *)&visible;',False),
            ('alias-write','unsigned long','visible=3; return visible;',False),
            ('alias-pointer','unsigned long *','return (unsigned long)visible;',False),
            ('alias-native-pointer','unsigned long','return visible;',False),
            ('alias-escape','unsigned long','sink(&visible); return visible;',False),
            ('alias-atomic','unsigned long','return __atomic_load_n(&visible,__ATOMIC_RELAXED);',False)]:
            folder=tmp_path/label;folder.mkdir()
            native_image=pointer_image if label=='alias-native-pointer' else image
            (folder/'source.c').write_text('extern '+kind+' visible; extern void sink(void *); unsigned long reader(void){'+body+'}\n')
            run(label+'-source',['clang-18','-g0','-O0','-target','bpf','-emit-llvm','-c',folder/'source.c','-o',folder/'source.bc'])
            run(label+'-fallback',['opt-18','-load-pass-plugin='+str(plugin),'-passes=ebpfos-native-kernel-globals,verify',folder/'source.bc','-o',folder/'fallback.bc'],
                env={**os.environ,'EBPFOS_NATIVE_IMAGE':str(tmp_path/'native')})
            for origin in ('source','fallback'):
                bound=folder/(origin+'-bound.bc')
                rebound=json.loads(run(label+'-'+origin+'-bind',['opt-18','-load-pass-plugin='+str(plugin),'-passes=ebpfos-native-kernel-globals,verify',folder/(origin+'.bc'),'-o',bound],
                    env={**os.environ,'EBPFOS_NATIVE_IMAGE':str(native_image)}))
                typed=any(row.get('symbol')=='target' and row['status']=='typed kernel symbol' and row.get('linker_alias') for row in rebound['bindings'])
                assert typed==expected,(label,origin,rebound)
                text=run(label+'-'+origin+'-ir',['llvm-dis-18',bound,'-o','-'])
                (folder/(origin+'-projected.ll')).write_text(re.sub(r'@target(?=[^a-zA-Z0-9_.$]|$)','@visible',text))
                run(label+'-'+origin+'-body',['llvm-diff-18',folder/(origin+'.bc'),folder/(origin+'-projected.ll'),'reader'])
                # Atomic loads need the ordinary memory-lowering pipeline;
                # this control checks the unchanged IR and binding refusal.
                if label!='alias-atomic':
                    run(label+'-'+origin+'-codegen',['llc-18','-march=bpf','-filetype=obj',bound,'-o',folder/(origin+'.o')])
                run(label+'-'+origin+'-repeat',['opt-18','-load-pass-plugin='+str(plugin),'-passes=ebpfos-native-kernel-globals,verify',bound,'-o',folder/'again.bc'],
                    env={**os.environ,'EBPFOS_NATIVE_IMAGE':str(native_image)})
                run(label+'-'+origin+'-idempotent',['llvm-diff-18',bound,folder/'again.bc'])


        # The same const-void shape from another frontend is an authored
        # description, not evidence that the compiler lost a source witness.
        text=run('authored-ir',['llvm-dis-18',tmp_path/'alias-read/fallback.bc','-o','-'])
        assert 'producer: "native symbol relocation"' in text
        (tmp_path/'authored.ll').write_text(text.replace('producer: "native symbol relocation"','producer: "source frontend"'))
        rebound=json.loads(run('authored-bind',['opt-18','-load-pass-plugin='+str(plugin),'-passes=ebpfos-native-kernel-globals,verify',tmp_path/'authored.ll','-o',tmp_path/'authored-bound.bc'],
            env={**os.environ,'EBPFOS_NATIVE_IMAGE':str(image)}))
        assert not any(row['status']=='typed kernel symbol' for row in rebound['bindings']),rebound
        run('authored-preserved',['llvm-diff-18',tmp_path/'authored.ll',tmp_path/'authored-bound.bc'])


@pytest.mark.parametrize('case', ['extent', 'variable-contract'])
def test_unavailable_allocation_metadata_does_not_abort_preparation(tmp_path, case):
    from tools.componentizer.tests.test_elf_types import sections
    def run(label, argv, **kwargs):
        result = subprocess.run(list(map(str, argv)), capture_output=True, **kwargs)
        (tmp_path/(label+'.log')).write_bytes(result.stdout+result.stderr)
        result.check_returncode()
        return result.stdout
    source = tmp_path/'source.c'
    source.write_text('volatile unsigned long word __attribute__((btf_decl_tag("storage:optional")))=17;\n'
        'unsigned long reader(void){return word;} int main(void){return reader()!=17;}\n')
    image = tmp_path/'native'
    run('native', ['clang-18', '-O0', '-g', '-no-pie', source, '-o', image])
    run('types', ['clang-18', '-O0', '-g', '-target', 'bpf', '-c', source, '-o', tmp_path/'types.o'])
    run('type-data', ['llvm-objcopy-18', '--dump-section=.BTF='+str(tmp_path/'types.btf'), tmp_path/'types.o'])
    if case == 'extent':
        data = bytearray(image.read_bytes())
        _, areas = sections(data)
        symbols, entries = areas['.symtab']
        strings = areas['.strtab'][1]
        for offset in range(0, len(entries), symbols[9]):
            index = struct.unpack_from('<I', entries, offset)[0]
            name = strings[index:strings.index(0, index)].decode()
            if name == 'word':
                struct.pack_into('<Q', data, symbols[4]+offset+16, areas['.data'][0][5]+1)
                break
        else:
            raise AssertionError('native storage symbol missing')
        image.write_bytes(data)
    prepare = build('native_set/prepare_global_vars.cpp')
    run('prepare', [prepare, image, tmp_path/'types.btf', '--typed-storage'])
    run('attach', ['llvm-objcopy-18', '--add-section=.BTF='+str(tmp_path/'types.btf'), image, tmp_path/'image'])
    run('source', ['clang-18', '-O0', '-g', '-target', 'bpf', '-emit-llvm', '-c', source, '-o', tmp_path/'source.bc'])
    plugin = build('native_set/kernel_global_storage_pass.cpp', plugin=True)
    result = run('storage', ['opt-18', '-load-pass-plugin='+str(plugin),
        '-passes=ebpfos-native-kernel-globals,verify', tmp_path/'source.bc', '-o', tmp_path/'bound.bc'],
        env={**os.environ, 'EBPFOS_NATIVE_IMAGE':str(tmp_path/'image')})
    assert any(row.get('symbol') == 'word' and row['status'] == 'native symbol relocation'
               for row in json.loads(result)['bindings'])
    run('unchanged', ['llvm-diff-18', tmp_path/'source.bc', tmp_path/'bound.bc', 'reader', 'main'])
    run('backend', ['llc-18', '-march=bpf', '-filetype=obj', tmp_path/'bound.bc', '-o', tmp_path/'program.o'])
    assert b'word' in run('relocations', ['llvm-readelf-18', '-r', tmp_path/'program.o'])
