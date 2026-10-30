"""The compiler retains native source after configuration and full LTO."""
import os
import subprocess

from tests.toolchain import build


def test_native_source_has_current_record_extents_without_literal_rewriting(tmp_path):
    plugin = build('whole_kernel/native_linkage_names.cpp', plugin=True)
    source = tmp_path/'source.c'
    source.write_text('''
struct record { unsigned long first;
#ifdef CURRENT_LAYOUT
 unsigned long added;
#endif
 unsigned long last; };
__attribute__((noinline,used)) unsigned long extent(void) { return sizeof(struct record); }
__attribute__((noinline,used)) unsigned long stride(struct record *p) { return (char *)(p+1)-(char *)p; }
__attribute__((noinline,used)) unsigned long tail(struct record *p) { return p->last; }
__attribute__((noinline,used)) unsigned long literal(void) { return 16; }
''')
    env = {k:v for k,v in os.environ.items() if k != 'EBPFOS_NATIVE_SOURCE_IR'}
    # The old source is a negative control, never an input to a constant patch.
    old = tmp_path/'old.ll'
    subprocess.run(['clang-18','-O2','-g','-S','-emit-llvm',source,'-o',old], check=True, env=env)
    for function in ['extent','stride']:
        body=old.read_text().split('@'+function+'(',1)[1].split('\n}',1)[0]
        assert 'ret i64 16' in body
    inputs = tmp_path/'current.bc'
    captured = tmp_path/'native-source.bc'
    subprocess.run(['clang-18','-O2','-g','-DCURRENT_LAYOUT','-flto',
        '-fpass-plugin='+str(plugin),'-c',source,'-o',inputs], check=True,
        env={**env,'EBPFOS_NATIVE_SOURCE_IR':str(captured)})
    # A frontend unit must not publish itself as the complete native input.
    assert not captured.exists()
    peer = tmp_path/'peer.c'
    peer.write_text('struct record { unsigned long words[5]; };'
        '__attribute__((noinline,used)) unsigned long peer_extent(void) { return sizeof(struct record); }')
    subprocess.run(['clang-18','-O2','-g','-flto','-c',peer,'-o',tmp_path/'peer.bc'],check=True,env=env)
    for name, selected in [('plain',env),('captured',{**env,'EBPFOS_NATIVE_SOURCE_IR':str(captured)})]:
        subprocess.run(['ld.lld-18','-r','--load-pass-plugin='+str(plugin),
            inputs,tmp_path/'peer.bc','-o',tmp_path/(name+'.o')], check=True, env=selected)
    text = subprocess.check_output(['llvm-dis-18',captured,'-o','-'], text=True)
    for function, value in [('extent',24),('stride',24),('literal',16),('peer_extent',40)]:
        body = text.split('@'+function+'(',1)[1].split('\n}',1)[0]
        assert 'ret i64 '+str(value) in body
    assert 'name: "added"' in text
    for version in ['plain','captured']:
        dump = subprocess.check_output(['llvm-objdump-18','-d',tmp_path/(version+'.o')], text=True)
        (tmp_path/(version+'.asm')).write_text(dump.split('Disassembly of section',1)[1])
    assert (tmp_path/'plain.asm').read_text() == (tmp_path/'captured.asm').read_text()
    main = tmp_path/'main.c'
    main.write_text('''
extern unsigned long extent(void),stride(void *),tail(void *),literal(void),peer_extent(void);
int main(void) { unsigned long data[]={7,11,19};
 return extent()!=24 || stride(data)!=24 || tail(data)!=19 || literal()!=16 || peer_extent()!=40; }
''')
    # Recompiling the retained input agrees with the native link. No search
    # for an old numeric value, synthesized offset or runtime adapter exists.
    for version in ['captured.o','native-source.bc']:
        program = tmp_path/(version+'.check')
        subprocess.run(['clang-18',main,tmp_path/version,'-o',program], check=True)
        subprocess.run([program], check=True)
