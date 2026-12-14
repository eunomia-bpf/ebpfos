"""Real ELF/library compatibility; live migration is covered in KVM."""
import errno
import subprocess
from pathlib import Path

import pytest
from runtime.link.component_version import ComponentVersion
from tools.kvm_guest import case_option


@pytest.fixture
def prepared(request):
    supplied=case_option(request, '--inputs', type=Path)
    if not supplied:pytest.skip('add prepared libraries and objects to --guest-config for this test')
    return Path(supplied)


def component():
    return dict(members=['v_epoch_sum','v_epoch_add'],
                entry_points=['v_epoch_add','v_epoch_sum'])


def callbacks():
    return dict(members=['v_epoch_forward','v_epoch_reverse'],
                entry_points=['v_epoch_forward','v_epoch_reverse'])


@pytest.mark.parametrize('name',['libcomponent.so','old-libcomponent.so'])
def test_existing_native_objects_and_member_lookup(prepared,name):
    with ComponentVersion(component(),prepared/'first.o',library=prepared/name)as version:
        assert {p['member'] for p in version.programs()}==set(component()['members'])
        assert version.program_fd('v_epoch_sum')==-1
        with pytest.raises(OSError) as internal:version.program_fd('v_epoch_forward')
        assert internal.value.errno==errno.ENOENT
        with pytest.raises(OSError)as failure:version.program_fd('missing')
        assert failure.value.errno==errno.ENOENT
    with ComponentVersion(callbacks(),prepared/'callbacks-first.o',library=prepared/name) as version:
        assert version.program_fd('v_epoch_forward')==-1
        assert len(version.programs())==2


def test_old_library_reports_missing_epoch_export(prepared):
    with pytest.raises(ValueError, match='predates the safety-policy profiles'):
        ComponentVersion(component(), prepared/'first.o', library=prepared/'old-libcomponent.so', policy='safe')
    with ComponentVersion(component(),prepared/'first.o',library=prepared/'old-libcomponent.so')as version:
        with pytest.raises(OSError) as unsupported:
            version.bind(scope='pid', pid=1)
        assert unsupported.value.errno == errno.EOPNOTSUPP
        with pytest.raises(AttributeError):version.link(module='owned_epoch_fixture',epoch=True)


def test_unsupported_scope_keeps_epoch_request(prepared):
    with ComponentVersion(component(),prepared/'first.o',library=prepared/'libcomponent.so')as version:
        for scope in ['cgroup','object']:
            with pytest.raises(OSError)as failure:version.bind(scope=scope,epoch=True,cgroup='/unused')
            assert failure.value.errno==errno.EOPNOTSUPP


def test_native_epoch_adapters_do_not_add_preconditions(tmp_path):
    root=Path(__file__).resolve().parents[2]
    source=tmp_path/'epoch.c'
    source.write_text(r'''
#include <assert.h>
#include "object_epoch.h"
#include "epoch_capture.h"
static int apply(void *context,unsigned int action) {
 int *value=context;*value+=action==RT_EPOCH_APPLY?10:-10;return 0;
}
int main(void) {
 struct rt_epoch_object object={.version=7};int calls=0;
 assert(rt_epoch_object_migrate(&object,1,2,apply,&calls)==0);
 assert(object.version==2 && calls==10);
 unsigned char frame[64]={0},backup[16]={0};void *targets[2];int payload=17;
 struct rt_epoch_snapshot snapshot={.targets=targets,.backup=backup,
  .capacity=2,.record_bytes=sizeof(payload)};
 assert(rt_epoch_snapshot_begin(&snapshot,frame,0)==0);
 assert(rt_epoch_snapshot_add(&snapshot,frame,&payload)==0);
 rt_epoch_snapshot_finish(&snapshot,frame);
 *(int *)rt_epoch_records(frame)=32;
 assert(rt_epoch_snapshot_commit(&snapshot,frame,0)==0 && payload==32);
 rt_epoch_snapshot_restore(&snapshot);assert(payload==17);
 assert(rt_epoch_snapshot_enumerate(&snapshot,frame,0)==0);
 assert(rt_epoch_snapshot_enumerate_add(&snapshot,&payload)==0);
 rt_epoch_snapshot_enumerate_finish(&snapshot);
 struct rt_epoch_snapshot *set[]={&snapshot};
 assert(rt_epoch_snapshot_capture_all(set,1)==0);
 payload=45;rt_epoch_snapshot_restore(&snapshot);assert(payload==17);
 return 0;
}
''')
    binary=tmp_path/'epoch'
    subprocess.run(['clang-18','-O2','-I'+str(root/'runtime/link'),source,'-o',binary],check=True)
    subprocess.run([binary],check=True)
    # Exercise the actual side adapter with a host stand-in for the livepatch
    # allocation API (the adapter is the __KERNEL__ half of object_side.h). Kernel lifetime behavior remains covered by its KVM case.
    includes=tmp_path/'linux';includes.mkdir()
    for name in ('errno.h','livepatch.h','slab.h'):
        (includes/name).write_text('')
    (includes/'errno.h').write_text('#include_next <linux/errno.h>\n')
    source.write_text(r'''
#include <assert.h>
#include <stdbool.h>
#include <stdlib.h>
#include <errno.h>
typedef unsigned gfp_t;
#define kcalloc(n,s,f) calloc(n,s)
#define kfree(p) free(p)
static void *shadow;
static void *klp_shadow_get(void *object,unsigned long id) {return shadow;}
static void *klp_shadow_get_or_alloc(void *object,unsigned long id,size_t bytes,
 unsigned flags,int (*ctor)(void *,void *,void *),void *work) {
 if(shadow)return shadow;
 void *candidate=calloc(1,bytes);
 if(!candidate)return 0;
 if(ctor(object,candidate,work)){free(candidate);return 0;}
 return shadow=candidate;
}
static void klp_shadow_free(void *object,unsigned long id,void (*dtor)(void *,void *)) {
 if(shadow){dtor(object,shadow);free(shadow);shadow=0;}
}
#include "object_side.h"
static int constructs,destructs;
static int construct(void *object,void *data,void *context) {
 if(*(int *)context<0)return -ECANCELED;
 ++constructs;*(int *)data=*(int *)context;return 0;
}
static void destroy(void *object,void *data){++destructs;}
int main(void) {
 int object=1,value=27;void *first=0,*second=0;
 struct rt_side_layout layout={.id=1,.version=3,.bytes=sizeof(int),.init=construct,.destroy=destroy};
 assert(!rt_side_first(&object,&layout,0,&value,&first));
 layout.version=9;layout.bytes+=16;
 assert(!rt_side_first(&object,&layout,0,&value,&second));
 assert(first==second && *(int *)second==27 && constructs==1);
 struct rt_side_request requests[]={{&layout,&value},{&layout,&value}};
 void *outputs[2];assert(!rt_side_first_many(&object,requests,2,0,outputs));
 assert(outputs[0]==first && outputs[1]==first && constructs==1);
 rt_side_forget(&object,1);assert(destructs==1);
 value=-1;second=(void *)1;
 assert(rt_side_first(&object,&layout,0,&value,&second)==-ECANCELED);
 assert(second==(void *)1 && !shadow && constructs==1);
 return 0;
}
''')
    subprocess.run(['clang-18','-O2','-D__KERNEL__','-I'+str(tmp_path),'-I'+str(root/'runtime/link'),source,'-o',binary],check=True)
    subprocess.run([binary],check=True)
    # Compile and execute retained pointer migration in the ordinary mode;
    # the generated C, rather than a preflight type whitelist, decides it.
    from tools import toolchain
    header=tmp_path/'types.h'
    header.write_text('struct before {int *pointer;unsigned char value;unsigned char tail[0];};\n'
                      'struct after {unsigned added;const int *pointer;unsigned long value;unsigned long tail[0];};\n')
    source.write_text('#include "types.h"\nstruct before a;struct after z;\n')
    schema=tmp_path/'schema.o'
    subprocess.run(['clang-18','-target','bpf','-O0','-g','-c',source,'-o',schema],check=True)
    generator=toolchain.path('test-migrate-typed_migration',jobs=4)
    subprocess.run([generator,schema,'before',schema,'after','types.h','added=7',
                    tmp_path/'generated.c',tmp_path/'migration.json'],check=True)
    source.write_text('#include <assert.h>\n#include "generated.c"\n'
      'int main(void) { int value=13; struct before a={&value,19};struct after z;\n'
      'assert(!rt_migrate_forward(&a,&z));assert(z.pointer==&value && z.value==19 && z.added==7);\n'
      'z.value=29;assert(!rt_migrate_reverse(&z,&a));assert(a.pointer==&value && a.value==29);return 0;}\n')
    subprocess.run(['clang-18','-O2',source,'-o',binary],check=True)
    subprocess.run([binary],check=True)
    # The alternate emitter copies enum and union storage through actual C
    # fields. Extra new fields use its existing zero initialization.
    header.write_text('enum mode {first=1,second=2};union payload {unsigned long value;unsigned char bytes[8];};\n'
                      'struct before {enum mode mode;union payload payload;};\n'
                      'struct after {unsigned extra,added;enum mode mode;union payload payload;};\n')
    source.write_text('#include "types.h"\nstruct before a;struct after z;\n')
    subprocess.run(['clang-18','-target','bpf','-O0','-g','-c',source,'-o',schema],check=True)
    subprocess.run([generator,schema,'before',schema,'after','types.h','added=7',
                    tmp_path/'generated.c',tmp_path/'migration.json','--require-null-pointers'],check=True)
    source.write_text('#include <assert.h>\n#include "generated.c"\n'
      'int main(void){struct before a={.mode=second,.payload.value=123};struct after z;\n'
      'assert(!rt_migrate_forward(&a,&z));assert(z.mode==second&&z.payload.value==123&&z.added==7&&!z.extra);\n'
      'z.mode=first;z.payload.value=456;assert(!rt_migrate_reverse(&z,&a));\n'
      'assert(a.mode==first&&a.payload.value==456);return 0;}\n')
    subprocess.run(['clang-18','-O2','-Wall','-Wextra','-Werror',source,'-o',binary],check=True)
    subprocess.run([binary],check=True)
    # Execute the existing C binding controls against canonical shared
    # field-metadata objects and real libbpf BTF; no kernel load is made.
    libbpf=toolchain.path('libbpf',jobs=4)
    for case in ('field_authority','field_authority_load'):
        objects=[toolchain.path('field-authority.o',jobs=4)]
        if case.endswith('_load'):
            objects.append(toolchain.path('field-authority-load.o',jobs=4))
        control=tmp_path/(case+'-control')
        subprocess.run(['clang-18','-O2','-I'+str(root/'kernel/tools/lib'),
                        '-I'+str(toolchain.path('libcomponent.so',jobs=4).parent.parent/'uapi'),
                        '-I'+str(root/'kernel/tools/include/uapi'),
                        root/'tools/componentizer/idioms'/('test_'+case+'.c'),
                        *objects,libbpf,'-lelf','-lz','-lzstd','-o',control],check=True)
        subprocess.run([control,*([tmp_path/'fields.tsv'] if case.endswith('_load') else [])],check=True)
    # Read the real loader's plan/frame functions without entering its CLI,
    # loading BPF, publishing replacements or running a workload.
    loader=toolchain.path('image-link',jobs=4)
    sdk=loader.parent.parent
    harness=tmp_path/'plan-control.c'
    harness.write_text('#define main image_link_cli\n#include "'+str(root/'runtime/link/image_link.c')+'"\n#undef main\n#include <assert.h>\n'
      'int main(int argc,char **argv){assert(argc==3);assert(!read_plan(argv[1])&&!count);\n'
      'assert(!read_plan(argv[2])&&count==5);assert(entries[1].load_index==0);\n'
      'assert(entries[2].target_id==0&&!entries[2].table_only);\n'
      'assert(!entries[3].table_only&&!entries[4].target[0]);\n'
      'assert(!read_frames(objects)&&objects->nframes==2);return 0;}\n')
    empty_plan=tmp_path/'empty-plan.tsv';empty_plan.write_text('')
    frames=tmp_path/'frames.tsv';frames.write_text('entry\t4294967296 extra\nentry\t8\n')
    plan=tmp_path/'plan.tsv'
    plan.write_text('program.o\tentry\ttarget\ttrusted\t'+str(frames)+'\n'
      'program.o\tentry\ttarget\tverified\tother-frames\n'
      'program.o\tentry\ttarget\tauto\t'+str(frames)+'\t0\n'
      'program.o\tentry\ttarget\tcustom\tother-frames\t0\tcustom\n'
      'program.o\tentry\t\ttrusted\t'+str(frames)+'\n')
    control=tmp_path/'plan-control'
    objects=sdk/'CMakeFiles/image-link.dir/source/runtime/link'
    subprocess.run(['clang-18','-O2','-I'+str(root/'kernel/tools/lib'),
                    '-I'+str(sdk/'uapi'),'-I'+str(root/'kernel/tools/include/uapi'),
                    '-I'+str(root/'kernel/include/uapi'),harness,*[objects/(name+'.c.o') for name in ('entry_bpf','kernel_rule','cgroup_rule')],
                    libbpf,'-lelf','-lz','-lzstd','-lpthread','-o',control],check=True)
    subprocess.run([control,empty_plan,plan],check=True)
    # Empty component metadata reaches the real libbpf object reader without
    # making a kernel load. Its programs remain unloaded and are closed here.
    import ctypes as C
    from runtime.link.component_version import _library
    library=_library(toolchain.path('libcomponent.so',jobs=4))
    handle=C.c_void_p()
    empty=(C.c_char_p*0)()
    result=library.rt_component_version_open(str(schema).encode(),empty,0,empty,0,C.byref(handle))
    assert result==0 and handle.value
    library.rt_component_version_close(handle)
    source.write_text('__attribute__((btf_decl_tag("component.native.member/other/module:target"),section("component/first"))) int first(void *ctx) { return 1; }\n'
                      '__attribute__((section("component/first"))) int second(void *ctx) { return 2; }\n')
    subprocess.run(['clang-18','-target','bpf','-O0','-g','-c',source,'-o',schema],check=True)
    names=(C.c_char_p*1)(b'first');handle=C.c_void_p()
    result=library.rt_component_version_open(str(schema).encode(),names,1,names,1,C.byref(handle))
    assert result==0 and handle.value
    library.rt_component_version_close(handle)
    # Entry declarations extend the requested member set automatically.
    handle=C.c_void_p()
    result=library.rt_component_version_open(str(schema).encode(),empty,0,names,1,C.byref(handle))
    assert result==0 and handle.value
    library.rt_component_version_close(handle)
    # The actual libbpf open still reports its own missing extern BTF.
    # Removing a local policy does not manufacture a successful open.
    source.write_text('extern int imported(int) __attribute__((section(".ksyms")));\n'
                      '__attribute__((section("component/second"))) int second(void *ctx){return imported(7); }\n')
    subprocess.run(['clang-18','-target','bpf','-O0','-g','-c',source,'-o',schema],check=True)
    imported=(C.c_char_p*1)(b'imported');handle=C.c_void_p()
    result=library.rt_component_version_open(str(schema).encode(),imported,1,empty,0,C.byref(handle))
    import errno
    assert result==-errno.ENOENT and not handle.value
