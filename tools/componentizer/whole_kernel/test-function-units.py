#!/usr/bin/env python3
"""Per-function/source-closure linking; optional focused Native BPF execution."""
import argparse
import csv
import json
from pathlib import Path
import subprocess
import tempfile
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from functools import partial
from tools.common import run_logged

SOURCE = '''
__attribute__((noinline)) long leaf(long x) { return x * 3 + 7; }
extern long alternate(long) __attribute__((alias("leaf")));
__attribute__((noinline)) long middle(long x) { return alternate(x) - 2; }
__attribute__((noinline)) long root(long x) { return middle(x) + leaf(x + 1); }
'''
DRIVER = '''
extern long root(long);
int main(void) {
  for (long x = -100; x <= 100; ++x) if (root(x) != 6*x+15) return 1;
  return 0;
}
'''


def source_initializer_control(out,run):
    # New Source records can initialize fields with other Source allocations
    # and compiled function addresses. Scalar-only cells do not exercise those
    # ELF data relocations. Compare address identity without dereferencing an
    # uninitialized pointer or executing an indirect call.
    initializer=out/'initializers';initializer.mkdir(exist_ok=True)
    (initializer/'probe.c').write_text('''long source_value=41;
__attribute__((noinline,used)) static long source_function(long value){return value+1;}
long source_array[2]={13,17};
long *source_pointer=&source_value;
long (*source_callback)(long)=source_function;
long *source_offset_pointer=&source_array[1];
__attribute__((section("syscall"))) int storage_probe(void *ctx){
 (void)ctx;
 int result=(source_pointer!=&source_value) | ((source_callback!=source_function)<<1) |
            ((source_offset_pointer!=&source_array[1])<<4);
 source_pointer=0;source_callback=0;source_offset_pointer=0;
 return result | ((source_pointer!=0 || source_callback!=0 || source_offset_pointer!=0)<<2) |
        ((source_function(source_value)!=source_value+1)<<3);
}
char LICENSE[] __attribute__((section("license"),used))="GPL";
''')
    (initializer/'driver.c').write_text('extern int storage_probe(void *);\nint main(void){return storage_probe(0);}\n')
    run(['clang-18','-O2',initializer/'probe.c',initializer/'driver.c','-o',initializer/'execute'],record=out/'commands.log')
    run([initializer/'execute'],record=out/'commands.log')
    run(['clang-18','-target','bpf','-O2','-g','-c',initializer/'probe.c',
         '-o',initializer/'probe.o'],record=out/'commands.log')
    return initializer/'probe.o'


def source_static_call_control(out,run,compiler,retarget,*,shared=False,generated=False,logical=False):
    from tests.toolchain import ROOT
    folder=out/'static-calls';folder.mkdir(exist_ok=True)
    source=ROOT/'runtime/tests/fixtures/source_static_calls.c'
    run(['clang-18',*(['-DSOURCE_SHARED_STATIC_CALLS']if shared else []),
         *(['-DSOURCE_GENERATED_STATIC_DATA']if generated else []),'-O2','-g','-mstack-alignment=8','-fno-stack-protector',
         *(['-DSOURCE_LOGICAL_STATIC_CALLS']if logical else []),
         '-fno-omit-frame-pointer','-fno-asynchronous-unwind-tables','-emit-llvm',
         '-c',source,'-o',folder/'source.bc'],record=out/'commands.log')
    run([retarget,folder/'source.bc',folder/'lowered.bc','--source-sections',
         *(['--source-storage']if generated else [])],record=out/'commands.log')
    run([compiler,'-stack-size-section',folder/'lowered.bc','-o',folder/'probe.o'],record=out/'commands.log')
    return folder/'probe.o'


def source_storage_guest(out,storage_objects,kernel_image,run,*,trusted=False,shared=False,load_only=False):
    from tests.toolchain import ROOT,libbpf
    from tools.kvm_guest import guest
    import gzip
    check=out/'check.c'
    check.write_text('''#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <assert.h>
#include <stdio.h>
#include "source_initializers.h"
int main(void) {
 setbuf(stdout,NULL);
 const char *paths[]={@PATHS@};
 for(unsigned i=0;i<sizeof(paths)/sizeof(paths[0]);++i) {
  FILE *input=fopen(paths[i],"rb");assert(input);
  assert(!fseek(input,0,SEEK_END));long bytes=ftell(input);assert(bytes>0);rewind(input);
  void *data=malloc(bytes);assert(data);assert(fread(data,1,bytes,input)==(size_t)bytes);fclose(input);
  struct rt_source_native_storage *storage=NULL;
  unsigned owner_id=0;
  int prepared=rt_source_native_prepare(data,bytes,&storage);
  printf("SOURCE_NATIVE_STORAGE object=%u rc=%d symbols=%zu\\n",i,prepared,storage?storage->count:0);
  assert(!prepared);
  if(storage) {
   struct bpf_program *owner=bpf_object__find_program_by_name(storage->owner,storage->program);
   /* This control keeps the allocation owner pinned through guest shutdown.
    * Shared-address execution is separate from deferred retirement proof. */
   assert(owner);assert(!bpf_obj_pin(bpf_program__fd(owner),"/sys/fs/bpf/source-native-owner"));
   struct bpf_prog_info info={};unsigned length=sizeof(info);
   assert(!bpf_prog_get_info_by_fd(bpf_program__fd(owner),&info,&length));owner_id=info.id;
   char path[128];snprintf(path,sizeof(path),"/output/storage-%u-linked.o",i);
   FILE *linked=fopen(path,"wb");assert(linked);assert(fwrite(data,1,bytes,linked)==(size_t)bytes);fclose(linked);
  }
  struct bpf_object *object=bpf_object__open_mem(data,bytes,NULL);
  assert(!libbpf_get_error(object));
  assert(!rt_source_native_reuse(storage,object));
  if(@TRUSTED@) {
   struct bpf_program *p;
   bpf_object__for_each_program(p,object)
    bpf_program__set_flags(p,bpf_program__flags(p)|BPF_F_EBPFOS_COMPONENT|BPF_F_TRUSTED_KERNEL);
  }
  int loaded=bpf_object__load(object);
  printf("SOURCE_STORAGE_LOAD object=%u trusted=%u rc=%d\\n",i,@TRUSTED@,loaded);
  assert(!loaded);
  int initialized=rt_source_initializers(object,data,bytes);
  printf("SOURCE_INITIALIZERS object=%u rc=%d\\n",i,initialized);assert(!initialized);
  int native_initialized=rt_source_native_initializers(storage,object,data,bytes);free(data);
  printf("SOURCE_NATIVE_INITIALIZERS object=%u rc=%d\\n",i,native_initialized);assert(!native_initialized);
  if(@LOAD_ONLY@) {
   struct bpf_program *loaded_program;
   bpf_object__for_each_program(loaded_program,object) {
    int fd=bpf_program__fd(loaded_program);if(fd<0)continue;
    struct bpf_prog_info info={};unsigned length=sizeof(info);
    assert(!bpf_prog_get_info_by_fd(fd,&info,&length));
    printf("SOURCE_COMPONENT_LOAD program=%s id=%u type=%u\\n",
     bpf_program__name(loaded_program),info.id,info.type);
   }
   bpf_object__close(object);rt_source_native_close(storage);
   continue;
  }
  struct bpf_program *program=bpf_object__find_program_by_name(object,"storage_probe");
  assert(program);LIBBPF_OPTS(bpf_test_run_opts,run);
  int rc=bpf_prog_test_run_opts(bpf_program__fd(program),&run);
  printf("SOURCE_STORAGE_RESULT object=%u test_rc=%d retval=%u\\n",i,rc,run.retval);
  struct bpf_program *peer=bpf_object__find_program_by_name(object,"storage_peer");
  if(peer) {
   LIBBPF_OPTS(bpf_test_run_opts,peer_run);
   int peer_rc=bpf_prog_test_run_opts(bpf_program__fd(peer),&peer_run);
   printf("SOURCE_STORAGE_PEER object=%u test_rc=%d retval=%u\\n",i,peer_rc,peer_run.retval);
   assert(!peer_rc);assert(!peer_run.retval);
  }
  struct bpf_map *map;
  bpf_object__for_each_map(map,object) {
   if(!bpf_map__is_internal(map) || !strstr(bpf_map__name(map),".bss"))continue;
   unsigned size=bpf_map__value_size(map),key=0;void *value=calloc(1,size);
   if(value && !bpf_map_lookup_elem(bpf_map__fd(map),&key,value)) {
    char path[128];snprintf(path,sizeof(path),"/output/storage-%u-bss.bin",i);
    FILE *capture=fopen(path,"wb");if(capture){fwrite(value,1,size,capture);fclose(capture);}
   }
   free(value);
  }
  assert(!rc);assert(!run.retval);
  bpf_object__close(object);
  rt_source_native_close(storage);
  if(owner_id) {
   int retained=bpf_prog_get_fd_by_id(owner_id);
   printf("SOURCE_NATIVE_OWNER object=%u retained_pin=%u\\n",i,retained>=0);
   assert(retained>=0);close(retained);
  }
 }
 puts("SOURCE_STORAGE_KVM_PASS requested storage objects");
 return 0;
}
'''.replace('@LOAD_ONLY@',str(int(load_only))).replace('@TRUSTED@',str(int(trusted))).replace('@PATHS@',','.join(json.dumps('/storage-'+str(i)+'.o')for i in range(len(storage_objects)))))
    binary=out/'check'
    run(['clang-18','-O2','-static','-I'+str(ROOT/'runtime/link'),
         '-I'+str(ROOT/'kernel/tools/include/uapi'),'-I'+str(ROOT/'kernel/tools/lib'),
         '-I'+str(ROOT/'kernel/tools/include'),check,libbpf(),'-lelf','-lz','-lzstd','-o',binary],record=out/'commands.log')
    files={'check':binary,**{'storage-'+str(i)+'.o':obj for i,obj in enumerate(storage_objects)}}
    launch='set -e\n'+('mount -t bpf bpf /sys/fs/bpf\n'if shared else '')+'/check > /output/check.stdout 2> /output/check.stderr\n'
    guest(out/'storage-guest',out/'storage-kvm',kernel_image,files,launch,'run',
          memory_mib=2048,timeout_seconds=180,retire_staging=True)
    raw=out/'storage-kvm/run'
    assert gzip.decompress((raw/'launch.rc.gz').read_bytes()).strip()==b'0'
    print(gzip.decompress((raw/'check.stdout.gz').read_bytes()).decode().strip())


def source_import_controls(linker,out,*,kernel_image=None):
    logs=[]
    run=partial(run_logged,commands=logs,text_record=True,text=True,check=__debug__,failure=lambda result,label,expected:AssertionError(logs[-1]))
    # Source-only cross-TU providers must not remain unavailable Native
    # imports; actual Native imports retain their existing boundary.
    providers=out/'source-providers';providers.mkdir(parents=True,exist_ok=True)
    (providers/'caller.ll').write_text('''target triple = "bpfel-unknown-none"
declare i64 @source_only(i64) section ".ksyms"
declare i64 @native_kept(i64) section ".ksyms"
declare i64 @variadic(i1 zeroext, ...)
define i64 @caller(i64 %x) {
 %a = call i64 @source_only(i64 %x)
 %b = call i64 @native_kept(i64 %a)
 %c = call i64 (i1, ...) @variadic(i1 zeroext true, i64 %b)
 ret i64 %c
}
''')
    bodies={'source_only':'define i64 @source_only(i64 %x) { ret i64 %x }',
            'native_kept':'define i64 @native_kept(i64 %x) { ret i64 %x }',
            'variadic':'define i64 @variadic(i1 %flag, ...) { ret i64 7 }'}
    for name,body in bodies.items():
        (providers/(name+'.ll')).write_text('target triple = "bpfel-unknown-none"\n'+body+'\n')
    for name in ('caller',*bodies):
        run(['llvm-as',providers/(name+'.ll'),'-o',providers/(name+'.bc')],record=out/'commands.log')
    (providers/'units.tsv').write_text('function\tunit\n'+''.join(
        name+'\t'+str(providers/(name+'.bc'))+'\n'for name in ('caller',*bodies)))
    (providers/'members').write_text('caller\nsource_only\nnative_kept\nvariadic\n')
    (providers/'native-symbols').write_text('native_kept\n')
    report=run([linker.resolve(),'--units',providers/'units.tsv','--compiled-units',
        '--members',providers/'members','--entry','caller','--native-symbols',providers/'native-symbols',
        '--out',providers/'linked.bc','--graph',providers/'calls.tsv'],record=out/'commands.log').stdout
    text=run(['llvm-dis',providers/'linked.bc','-o','-'],record=out/'commands.log').stdout
    assert 'source_only_import source_only' in report
    assert 'call i64 @source_only('in text and 'call i64 @native_kept___ebpfos_link_import('in text
    assert 'compiled_argument_extensions variadic attributes=1' in report
    # New public Source state must be one mutable cell across translation
    # units, while same-spelled file-local state remains distinct. Exercise
    # both LLVM link orders, including a pre-existing Native import spelling.
    storage_objects=[]
    for reader,writer in (('a_reader','z_writer'),('z_reader','a_writer')):
        folder=providers/reader;folder.mkdir(exist_ok=True)
        for name,local in ((reader,2),(writer,3)):
            body=(' %v = load i64, ptr @shared\n %l = load i64, ptr @local_cell\n'
                  ' %sum = add i64 %v, %l\n ret i64 %sum' if name==reader else
                  ' store i64 42, ptr @shared\n %l = load i64, ptr @local_cell\n ret i64 %l')
            public=('@shared = external global i64, section ".ksyms"' if name==reader else
                    '@shared = global i64 13, !dbg !3, !ebpfos.version.storage !8')
            body='\n'.join(line+', !dbg !12' for line in body.splitlines())
            text=('target triple = "bpfel-unknown-none"\n'+public+'\n'
                  '@local_cell = internal global i64 '+str(local)+', !dbg !4, !ebpfos.version.storage !8\n'
                  'define i64 @'+name+'() !dbg !10 {\n'+body+'\n}\n'
                  '!llvm.dbg.cu = !{!0}\n!llvm.module.flags = !{!6}\n'
                  '!0 = distinct !DICompileUnit(language: DW_LANG_C99, file: !1, producer: "control", '
                  'isOptimized: false, runtimeVersion: 0, emissionKind: FullDebug, globals: !5)\n'
                  '!1 = !DIFile(filename: "'+name+'.c", directory: "/")\n'
                  '!2 = !DIBasicType(name: "long", size: 64, encoding: DW_ATE_signed)\n'
                  '!3 = !DIGlobalVariableExpression(var: !7, expr: !DIExpression())\n'
                  '!4 = !DIGlobalVariableExpression(var: !9, expr: !DIExpression())\n'
                  '!5 = !{!3, !4}\n!6 = !{i32 2, !"Debug Info Version", i32 3}\n'
                  '!7 = distinct !DIGlobalVariable(name: "shared", scope: !0, file: !1, line: 1, '
                  'type: !2, isLocal: false, isDefinition: true)\n!8 = !{}\n'
                  '!9 = distinct !DIGlobalVariable(name: "local_cell", scope: !0, file: !1, line: 2, '
                  'type: !2, isLocal: true, isDefinition: true)\n'
                  '!10 = distinct !DISubprogram(name: "'+name+'", scope: !1, file: !1, '
                  'line: 3, type: !13, scopeLine: 3, spFlags: DISPFlagDefinition, unit: !0)\n'
                  '!12 = !DILocation(line: 3, column: 1, scope: !10)\n'
                  '!13 = !DISubroutineType(types: !14)\n!14 = !{!2}\n')
            (folder/(name+'.ll')).write_text(text)
            run(['llvm-as',folder/(name+'.ll'),'-o',folder/(name+'.bc')],record=out/'commands.log')
        (folder/'units.tsv').write_text('function\tunit\n'+''.join(
            name+'\t'+str(folder/(name+'.bc'))+'\n' for name in (reader,writer)))
        (folder/'members').write_text(reader+'\n'+writer+'\n')
        run([linker.resolve(),'--units',folder/'units.tsv','--compiled-units','--members',
            folder/'members','--entry',reader,'--entry',writer,'--out',folder/'linked.bc',
            '--graph',folder/'calls.tsv'],record=out/'commands.log')
        listing=run(['llvm-dis',folder/'linked.bc','-o','-'],record=out/'commands.log').stdout
        assert '@shared = 'in listing and '@shared = external'not in listing
        assert not any(line.startswith('@shared =') and '.ksyms'in line for line in listing.splitlines())
        run(['opt','-passes=verify',folder/'linked.bc','-disable-output'],record=out/'commands.log')
        run(['llc','-mtriple=bpf','-mcpu=v3','-filetype=obj',folder/'linked.bc','-o',folder/'linked.o'],record=out/'commands.log')
        (folder/'driver.c').write_text('extern long '+reader+'(void), '+writer+'(void);\n'
            'int main(void){return '+writer+'()!=3 || '+reader+'()!=44;}\n')
        run(['clang','-Wno-override-module',folder/'driver.c',folder/'linked.bc','-o',folder/'execute'],record=out/'commands.log')
        run([folder/'execute'],record=out/'commands.log')
        if kernel_image:
            (folder/'probe.c').write_text('extern long '+reader+'(void), '+writer+'(void);\n'
                '__attribute__((section("syscall"))) int storage_probe(void *ctx){return '
                +writer+'()!=3 || '+reader+'()!=44;}\n'
                'char LICENSE[] __attribute__((section("license"),used))="GPL";\n')
            run(['clang-18','-target','bpf','-O2','-g','-emit-llvm','-c',folder/'probe.c',
                 '-o',folder/'probe.bc'],record=out/'commands.log')
            run(['llvm-link-18',folder/'linked.bc',folder/'probe.bc','-o',folder/'probe-linked.bc'],record=out/'commands.log')
            run(['llc-18','-mtriple=bpf','-filetype=obj',folder/'probe-linked.bc','-o',folder/'probe.o'],record=out/'commands.log')
            storage_objects.append(folder/'probe.o')
    initializer=source_initializer_control(providers,run)
    if kernel_image:
        storage_objects.append(initializer)
        source_storage_guest(providers,storage_objects,kernel_image,run)
    print('SOURCE_IMPORT_CONTROL_PASS actual Native boundary, Source-only provider, variadic fixed-prefix extension')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('splitter', 'linker', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--source-imports-only',action='store_true')
    parser.add_argument('--source-initializers-only',action='store_true',help='isolate Source data/function pointer initializers without replaying the cross-TU controls')
    parser.add_argument('--source-static-calls-only',action='store_true',help='exercise Source targets and Native mutable direct-call sites without replaying storage controls')
    parser.add_argument('--source-shared-static-calls-only',action='store_true',help='cold-link two programs to one Source static-call key; retain the data owner through guest shutdown')
    parser.add_argument('--source-generated-native-storage-only',action='store_true',help='generate the shared Source key and aggregate from ordinary IR; execute the existing cross-program control')
    parser.add_argument('--source-logical-static-calls-only',action='store_true',help='compile logical Source SCT declarations to registered ordinary direct BPF calls')
    parser.add_argument('--source-storage-load-object',type=Path,help='load one retained real Source component and execute its cold initializers; keep the allocation owner pinned through guest shutdown')
    parser.add_argument('--compiler',type=Path,help='existing bpf-codegen for the static-call control')
    parser.add_argument('--retarget',type=Path,help='existing inlineasm-retarget for the static-call control')
    parser.add_argument('--kernel-image',type=Path,help='execute the existing storage control with BPF test_run in this Native kernel')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    if args.source_storage_load_object:
        from tools.aot.outputs import open_retained_gzip
        import shutil
        obj=args.out/'source-component.o'
        with open_retained_gzip(args.source_storage_load_object)as source,obj.open('wb')as target:
            shutil.copyfileobj(source,target)
        logs=[]
        run=partial(run_logged,commands=logs,text_record=True,text=True,check=__debug__,failure=lambda result,label,expected:AssertionError(logs[-1]))
        source_storage_guest(args.out,[obj],args.kernel_image,run,trusted=True,shared=True,load_only=True)
        return
    if args.source_static_calls_only or args.source_shared_static_calls_only or args.source_generated_native_storage_only or args.source_logical_static_calls_only:
        logs=[]
        run=partial(run_logged,commands=logs,text_record=True,text=True,check=__debug__,failure=lambda result,label,expected:AssertionError(logs[-1]))
        generated=args.source_generated_native_storage_only or args.source_logical_static_calls_only
        shared=args.source_shared_static_calls_only or generated
        obj=source_static_call_control(args.out,run,args.compiler,args.retarget,shared=shared,generated=generated,logical=args.source_logical_static_calls_only)
        if args.kernel_image:source_storage_guest(args.out,[obj],args.kernel_image,run,trusted=True,shared=shared)
        return
    if args.source_initializers_only:
        logs=[]
        run=partial(run_logged,commands=logs,text_record=True,text=True,check=__debug__,failure=lambda result,label,expected:AssertionError(logs[-1]))
        obj=source_initializer_control(args.out,run)
        if args.kernel_image:source_storage_guest(args.out,[obj],args.kernel_image,run)
        return
    if args.source_imports_only:
        source_import_controls(args.linker,args.out,kernel_image=args.kernel_image);return
    logs = []

    run = partial(run_logged, commands=logs, text_record=True, text=True, check=__debug__, failure=lambda result, label, expected: AssertionError(logs[-1]))

    with tempfile.TemporaryDirectory(prefix='function-units-') as directory:
        work = Path(directory)
        (work / 'source.c').write_text(SOURCE)
        (work / 'driver.c').write_text(DRIVER)
        run(['clang', '-O1', '-g', '-emit-llvm', '-c', work / 'source.c', '-o', work / 'source.bc'], record=args.out / 'commands.log').stdout
        run(['clang', work / 'driver.c', work / 'source.bc', '-o', work / 'oracle'], record=args.out / 'commands.log').stdout
        run([work / 'oracle'], record=args.out / 'commands.log').stdout
        command = [args.splitter.resolve(), '--input', work / 'source.bc']
        run([*command, '--out', work / 'units'], record=args.out / 'commands.log').stdout
        rows = list(csv.DictReader((work / 'units/functions.tsv').open(), delimiter='\t'))
        ids = {row['function']: row['id'] for row in rows}
        assert set(ids) == {'leaf', 'middle', 'root'}
        for row in rows:
            assert row['closure_defs'] == '1'
            listing = run(['llvm-dis', row['unit'], '-o', '-'], record=args.out / 'commands.log').stdout
            assert listing.count('define ') == 1
            run(['opt', '-passes=verify', row['unit'], '-disable-output'], record=args.out / 'commands.log').stdout
        middle = next(row for row in rows if row['function'] == 'middle')
        assert middle['internal_callees'] == ids['leaf']
        (work / 'members').write_text('leaf\nmiddle\nroot\n')
        run([args.linker.resolve(), '--units', work / 'units/functions.tsv', '--members', work / 'members', '--out', work / 'linked.bc', '--graph', work / 'calls.tsv'], record=args.out / 'commands.log').stdout
        graph = list(csv.DictReader((work / 'calls.tsv').open(), delimiter='\t'))
        assert len(graph) == 3 and all(row['kind'] == 'compiled_direct' for row in graph)
        run(['clang', work / 'driver.c', work / 'linked.bc', '-o', work / 'linked'], record=args.out / 'commands.log').stdout
        run([work / 'linked'], record=args.out / 'commands.log').stdout
        run(['llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'linked.bc', '-o', work / 'linked.o'], record=args.out / 'commands.log').stdout
        # Native startup and kernel units can retain different address models
        # after successful BPF emission. Their BPF composition shares one.
        for name, model, body in (
                ('model_root', 2, 'declare i64 @model_leaf(i64)\n'
                 'define i64 @model_root(i64 %x) { %v = call i64 @model_leaf(i64 %x) ret i64 %v }'),
                ('model_leaf', 1, 'define i64 @model_leaf(i64 %x) { %v = add i64 %x, 7 ret i64 %v }')):
            (work/(name+'.ll')).write_text('target triple = "bpfel"\n'+body+'\n'
                '!llvm.module.flags = !{!0}\n'
                '!0 = !{i32 1, !"Code Model", i32 '+str(model)+'}\n')
            run(['llvm-as', work / (name + '.ll'), '-o', work / (name + '.bc')], record=args.out / 'commands.log').stdout
        (work/'models.tsv').write_text('function\tunit\n'+''.join(
            name+'\t'+str(work/(name+'.bc'))+'\n' for name in ('model_root', 'model_leaf')))
        (work/'models.members').write_text('model_root\nmodel_leaf\n')
        run([args.linker.resolve(), '--units', work / 'models.tsv', '--compiled-units', '--members', work / 'models.members', '--entry', 'model_root', '--out', work / 'models.bc', '--graph', work / 'models.calls.tsv'], record=args.out / 'commands.log').stdout
        run(['llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'models.bc', '-o', work / 'models.o'], record=args.out / 'commands.log').stdout
        (work / 'selection').write_text(ids['root'] + '\n')
        run([*command, '--out', work / 'closure', '--closure', '--selection-file', work / 'selection'], record=args.out / 'commands.log').stdout
        closure = next(row for row in csv.DictReader((work / 'closure/functions.tsv').open(), delimiter='\t')
                       if row['function'] == 'root')
        assert closure['closure_defs'] == '3'
        run(['opt', '-passes=verify', closure['unit'], '-disable-output'], record=args.out / 'commands.log').stdout
        run(['clang', work / 'driver.c', closure['unit'], '-o', work / 'closure-oracle'], record=args.out / 'commands.log').stdout
        run([work / 'closure-oracle'], record=args.out / 'commands.log').stdout
        # A whole-module input can still have definitions outside the selected
        # component. Keep the original extraction behavior for that input.
        (work/'subset.c').write_text('long chosen(long x){return x+1;} '
                                   'long unrelated(long x){return x+9;}')
        run(['clang', '-O1', '-g', '-emit-llvm', '-c', work / 'subset.c', '-o', work / 'subset.bc'], record=args.out / 'commands.log').stdout
        (work/'subset.members').write_text('chosen\n')
        run([args.linker.resolve(), '--input', work / 'subset.bc', '--members', work / 'subset.members', '--entry', 'chosen', '--out', work / 'selected.bc', '--graph', work / 'selected.tsv'], record=args.out / 'commands.log').stdout
        selected = run(['llvm-dis', work / 'selected.bc', '-o', '-'], record=args.out / 'commands.log').stdout
        assert not any(line.startswith('define ') and '@unrelated(' in line
                       for line in selected.splitlines())
        (work/'subset-driver.c').write_text('extern long chosen(long); '
                                          'int main(void){return chosen(17)!=18;}')
        run(['clang', work / 'subset-driver.c', work / 'selected.bc', '-o', work / 'subset-execute'], record=args.out / 'commands.log').stdout
        run([work / 'subset-execute'], record=args.out / 'commands.log').stdout
        from runtime.tests.test_section_metadata_kvm import prepare_opaque_source_units
        opaque = work/'opaque';opaque.mkdir()
        _, manifest = prepare_opaque_source_units(opaque)
        products = json.loads(manifest.read_text())
        table = opaque/'units.tsv'
        table.write_text('function\tunit\n'+''.join(
            row['function']+'\t'+str(manifest.parent/row['id']/'lowered.bc')+'\n'
            for row in products))
        (opaque/'members').write_text(''.join(row['function']+'\n' for row in products))
        invocation = [args.linker.resolve(), '--units', table, '--compiled-units',
                      '--members', opaque/'members', '--entry', 'root',
                      '--out', opaque/'linked.bc', '--graph', opaque/'calls.tsv']
        assert 'compiled_argument_extensions helper attributes=1' in run([*invocation], record=args.out / 'commands.log').stdout
        (opaque/'driver.c').write_text(DRIVER.replace('6*x+15','13*x+7') +
            '\nunsigned long _copy_from_user(void *to,const void *from,unsigned long n){return 0;}\n'
            '_Bool is_vmalloc_addr(const void *p){return 0;}\n')
        run(['clang', '-Wno-override-module', opaque / 'driver.c', opaque / 'linked.bc', '-o', opaque / 'execute'], record=args.out / 'commands.log').stdout
        run([opaque / 'execute'], record=args.out / 'commands.log').stdout
        run(['opt', '-passes=globaldce', opaque / 'linked.bc', '-o', opaque / 'dce.bc'], record=args.out / 'commands.log').stdout
        linked = run(['llvm-dis', opaque / 'dce.bc', '-o', '-'], record=args.out / 'commands.log').stdout
        assert any(line.startswith('define ') and '@idle_view(' in line for line in linked.splitlines())
        assert not any(line.startswith('define ') and '@stack_view(' in line for line in linked.splitlines())
        assert '!ebpfos.inlined.calls =' in linked and '!"stack_view"' in linked
        # Exercise the packaging proof with the actual erased-body IR.
        from tests.toolchain import build
        lines = linked.splitlines()
        index = next(i for i,line in enumerate(lines) if line.startswith('define ') and '@root(' in line)
        assert 'section ".text"' in lines[index]
        lines[index] = lines[index].replace('section ".text"', 'section "component/root"')
        package_ir = '\n'.join(lines)+'\n'
        (opaque/'package.ll').write_text(package_ir)
        run(['llvm-as', opaque / 'package.ll', '-o', opaque / 'package-input.bc'], record=args.out / 'commands.log').stdout
        description = opaque/'component.json'
        description.write_text(json.dumps(dict(members=[row['function'] for row in products],
                                              entry_points=['root'])))
        packager = build('component_link/native_component.cpp')
        packaging = [packager,'--ir',description,opaque/'package-input.bc',opaque/'packaged.bc']
        run([*packaging], record=args.out / 'commands.log').stdout
        # Without selected-member retention, the real load-entry DCE loses
        # a private body that is not reached from this particular root.
        (opaque/'unretained.ll').write_text('\n'.join(
            line for line in lines if not line.startswith('@llvm.compiler.used ='))+'\n')
        run(['llvm-as', opaque / 'unretained.ll', '-o', opaque / 'unretained.bc'], record=args.out / 'commands.log').stdout
        run(['opt', '-passes=globaldce', opaque / 'unretained.bc', '-o', opaque / 'package-input.bc'], record=args.out / 'commands.log').stdout
        refused_retention = subprocess.run(list(map(str,packaging)),capture_output=True,text=True)
        (args.out/'member-retention-refusal.log').write_text(refused_retention.stdout+refused_retention.stderr)
        assert refused_retention.returncode and 'missing member body: idle_view' in refused_retention.stderr
        (opaque/'package.ll').write_text('\n'.join(
            line for line in lines if not line.startswith('!ebpfos.inlined.calls ='))+'\n')
        run(['llvm-as', opaque / 'package.ll', '-o', opaque / 'package-input.bc'], record=args.out / 'commands.log').stdout
        refused_member = subprocess.run(list(map(str,packaging)),capture_output=True,text=True)
        (args.out/'inlined-member-refusal.log').write_text(refused_member.stdout+refused_member.stderr)
        assert refused_member.returncode and 'missing member body: stack_view' in refused_member.stderr
        helper = next(row for row in products if row['function']=='helper')
        product = manifest.parent/helper['id']/'lowered.bc'
        text = run(['llvm-dis', product, '-o', '-'], record=args.out / 'commands.log').stdout
        assert 'name: "opaque"' in text
        # The linker no longer refuses on source debug types (bf1173bab1): two
        # distinct opaque declarations with one LLVM ABI link, and LLVM's own
        # ABI comparison stays the only gate.
        (opaque/'wrong.ll').write_text(text.replace(
            '!DICompositeType(tag: DW_TAG_structure_type, name: "opaque"',
            'distinct !DICompositeType(tag: DW_TAG_structure_type, name: "opaque"'))
        run(['llvm-as', opaque / 'wrong.ll', '-o', product.resolve()], record=args.out / 'commands.log').stdout
        refused = subprocess.run(list(map(str,invocation)),capture_output=True,text=True)
        (args.out/'opaque-distinct-link.log').write_text(refused.stdout+refused.stderr)
        assert refused.returncode == 0, refused.stderr
    print('FUNCTION_UNITS_HOST_PASS alias canonicalization, one body/unit, full closure, three compiled calls, BPF codegen, distinct opaque declarations linking and narrow-input normalization; 201 inputs per form; KVM unmeasured')


if __name__ == '__main__':
    main()
