"""Native helper calls and entry replacement use the retained C prototype."""
from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parents[2]


def test_native_kfunc_proto(tmp_path):
    source = (ROOT/'kernel/kernel/bpf/btf.c').read_text()
    start = source.index('int btf_native_func_proto_id(')
    implementation = source[start:source.index('\n}\n', start)+3]
    fixture = r'''
#include <bpf/btf.h>
#include <assert.h>
#include <errno.h>
#include <stdio.h>
typedef __u32 u32;
struct bpf_prog;
#define KSYM_NAME_LEN 512
#define KF_IMPLICIT_ARGS (1 << 16)
#define btf_type_by_id btf__type_by_id
#define btf_name_by_offset btf__name_by_offset
#define btf_type_is_func btf_is_func
#define btf_type_is_func_proto btf_is_func_proto
#define btf_find_by_name_kind btf__find_by_name_kind
enum btf_kfunc_hook { BTF_KFUNC_HOOK_COMMON, BTF_KFUNC_HOOK_STRUCT_OPS, BTF_KFUNC_HOOK_MAX };
static u32 implicit, missing, restricted, flags = KF_IMPLICIT_ARGS;
static u32 *btf_kfunc_flags(const struct btf *btf, u32 id, const struct bpf_prog *prog)
{ return id == implicit || id == missing ? &flags : NULL; }
static u32 *btf_kfunc_id_set_contains(const struct btf *btf, enum btf_kfunc_hook hook, u32 id)
{ return id == restricted && hook == BTF_KFUNC_HOOK_STRUCT_OPS ? &flags : NULL; }
'''
    fixture += implementation
    fixture += r'''
int main(void)
{
 struct btf *btf = btf__new_empty();assert(btf);
 int pointer = btf__add_ptr(btf, 0);
 int public = btf__add_func_proto(btf, 0);
 assert(!btf__add_func_param(btf, "object", pointer));
 implicit = btf__add_func(btf, "drop", BTF_FUNC_GLOBAL, public);
 int native = btf__add_func_proto(btf, 0);
 assert(!btf__add_func_param(btf, "object", pointer));
 assert(!btf__add_func_param(btf, "metadata", pointer));
 assert(btf__add_func(btf, "drop_impl", BTF_FUNC_GLOBAL, native) > 0);
 assert(btf_native_func_proto_id(btf, implicit, NULL) == native);
 /* The public BPF signature is retained for its ordinary verifier path. */
 assert(btf__type_by_id(btf, implicit)->type == public);
 assert(btf_vlen(btf__type_by_id(btf, public)) == 1);
 assert(btf_vlen(btf__type_by_id(btf, native)) == 2);
 flags = 0;
 assert(btf_native_func_proto_id(btf, implicit, NULL) == public);
 flags = KF_IMPLICIT_ARGS;
 /* The dummy source-load program need not share a kfunc's BPF hook. */
 restricted = btf__add_func(btf, "scheduler", BTF_FUNC_GLOBAL, public);
 assert(btf__add_func(btf, "scheduler_impl", BTF_FUNC_GLOBAL, native) > 0);
 assert(btf_native_func_proto_id(btf, restricted, NULL) == native);
 missing = btf__add_func(btf, "missing", BTF_FUNC_GLOBAL, public);
 assert(btf_native_func_proto_id(btf, missing, NULL) == -ENOENT);
 assert(btf_native_func_proto_id(btf, public, NULL) == -EINVAL);
 assert(btf_native_func_proto_id(btf, 0, NULL) == -EINVAL);
 btf__free(btf);return 0;
}
'''
    path = tmp_path/'native-proto.c'
    path.write_text(fixture)
    binary = tmp_path/'native-proto'
    output = tmp_path/'libbpf'
    output.mkdir()
    archive = output/'libbpf.a'
    subprocess.run(['make', '-s', '-C', ROOT/'kernel/tools/lib/bpf',
                    'OUTPUT='+str(output)+'/', str(archive)], check=True)
    subprocess.run(['cc', '-O2', '-I'+str(ROOT/'kernel/tools/lib'),
                    '-I'+str(ROOT/'kernel/tools/include/uapi'), path,
                    archive, '-lelf', '-lz', '-lzstd', '-o', binary], check=True)
    subprocess.run([binary], check=True)
