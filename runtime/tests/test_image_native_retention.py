"""Only observed JIT failure selects native; other failures are pipeline bugs."""
import json
import subprocess
import errno

import pytest

from tests.toolchain import ROOT, WORK, libbpf


@pytest.mark.parametrize("refusal", [errno.EOPNOTSUPP, errno.EPROTOTYPE])
def test_failed_component_and_receipt(tmp_path, refusal):
    libbpf()
    uapi = tmp_path/'uapi/linux'
    uapi.mkdir(parents=True)
    subprocess.run(['sh', 'scripts/headers_install.sh',
                    'include/uapi/linux/bpf_kernel_rule.h',
                    str(uapi/'bpf_kernel_rule.h')], cwd=ROOT/'kernel', check=True)
    source = tmp_path/'check.c'
    source.write_text(r'''#define main image_link_main
#include "runtime/link/image_link.c"
#undef main
#include <assert.h>
int main(int argc, char **argv) {
 assert(argc == 3);
 int refusal=-atoi(argv[2]);
 struct object failed = {}, independent = {};
 struct entry set[] = {
  {.object=&failed,.target="first",.program="a",.fd=-1},
  {.object=&failed,.target="second",.program="b",.fd=44},
  {.object=&independent,.target="third",.program="c",.fd=55},
 };
 entries=set;count=3;
 failed.log="unsupported native call";
 failed.loading=&set[0];
 /* A plan error before a real load and resource exhaustion remain fatal. */
 assert(!retain_native_object(&failed,-ENOENT));
 assert(!retain_native_object(&failed,-ENOMEM));
 assert(!failed.native_error && set[1].fd==44);
 failed.loading=NULL;
 assert(!retain_native_object(&failed,-EINVAL));
 /* A libbpf relocation failure is a pipeline bug, not a JIT decision. */
 failed.load_error=refusal;
 assert(!retain_native_object(&failed,refusal));
 assert(!failed.native_error && set[1].fd==44);
 /* An actual missing JIT image is the only loader native outcome. */
 failed.native_error=refusal;
 assert(retain_native_object(&failed,refusal));
 assert(set[0].fd==-1 && set[1].fd==-1 && set[2].fd==55);
 assert(failed.native_error==refusal);
 assert(!strcmp(failed.native_rejection,failed.log));
 assert(!append_member("first",&set[0],"",NULL));
 assert(!append_member("second",&set[1],"",NULL));
 assert(!append_member("third",&set[2],"",NULL));
 /* A native private copy keeps the source function's aggregate native. */
 assert(!append_member("shared",&set[0],"",NULL));
 assert(!append_member("shared",&set[2],"",NULL));
 qsort(function_members,nfunction_members,sizeof(*function_members),compare_members);
 assert(!write_tier_result(argv[1],0,true,true));
 free_function_members();free(failed.native_rejection);
}
''')
    binary = tmp_path/'check'
    subprocess.run(['clang-18', '-O2', '-ffunction-sections', '-fdata-sections',
                    '-Wl,--gc-sections', '-I'+str(ROOT), '-I'+str(tmp_path/'uapi'),
                    '-I'+str(WORK/'uapi'), '-I'+str(ROOT/'kernel/tools/lib'),
                    source, '-o', binary], check=True)
    receipt = tmp_path/'receipt.json'
    subprocess.run([binary, receipt, str(refusal)], check=True)
    result = json.loads(receipt.read_text())
    assert result['linked_entries'] == result['restored_entries'] == 1
    assert result['loaded_programs'] == dict(verified=1, trusted=0)
    assert result['function_counts'] == dict(verified=1, trusted=0, native=3)
    for row in result['functions']:
        if row['function'] in ('first', 'second'):
            load = row['copies'][0]['load']
            assert load['tier'] == 'native' and load['native_error'] < 0
            assert load['native_rejection'] == 'unsupported native call'


def test_image_targets_share_one_program_loading_policy(tmp_path):
    libbpf()
    uapi=tmp_path/'uapi/linux';uapi.mkdir(parents=True)
    subprocess.run(['sh','scripts/headers_install.sh','include/uapi/linux/bpf_kernel_rule.h',
                    str(uapi/'bpf_kernel_rule.h')],cwd=ROOT/'kernel',check=True)
    source=tmp_path/'targets.c'
    source.write_text(r'''#define main image_link_main
#include "runtime/link/image_link.c"
#undef main
#include <assert.h>
int main(int argc, char **argv) {
 assert(argc==3);
 int rc=read_plan(argv[1]);
 if (atoi(argv[2])) {assert(rc==-EINVAL);return 0;}
 assert(!rc && count==3);
 assert(entries[0].load_index==0 && entries[1].load_index==0);
 assert(entries[2].load_index==2);
 assert(!strcmp(entries[0].target,"native_primary"));
 assert(!strcmp(entries[1].target,"native_peer"));
 assert(entries[0].object==entries[1].object);
}
''')
    binary=tmp_path/'targets'
    subprocess.run(['clang-18','-O2','-ffunction-sections','-fdata-sections','-Wl,--gc-sections',
                    '-I'+str(ROOT),'-I'+str(tmp_path/'uapi'),'-I'+str(WORK/'uapi'),
                    '-I'+str(ROOT/'kernel/tools/lib'),source,'-o',binary],check=True)
    first='one.o\troot\tnative_primary\tauto\t-\n'
    peer='one.o\troot\tnative_peer\tauto\t-\n'
    other='one.o\tother\tother\tauto\t-\n'
    plan=tmp_path/'image.tsv';plan.write_text(first+peer+other)
    subprocess.run([binary,plan,'0'],check=True)
    for invalid in (peer.replace('auto','trusted'),peer.replace('native_peer','native_primary'),
                    peer.replace('\t-\n','\tother-frames.tsv\n')):
        plan.write_text(first+invalid+other)
        subprocess.run([binary,plan,'1'],check=True)
