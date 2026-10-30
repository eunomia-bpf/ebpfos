"""Real liveness bitmap code preserves byte ranges without large C frames."""
from pathlib import Path
import subprocess
import pytest

ROOT=Path(__file__).resolve().parents[2]

def definition(text,signature):
    start=text.index(signature);opening=text.index('{',start);depth=1;end=opening+1
    while depth:
        depth+=(text[end]=='{')-(text[end]=='}');end+=1
    return text[start:end]+'\n'

@pytest.mark.parametrize('stack_bytes',[512,8192,32768])
def test_verifier_stack_masks(tmp_path,stack_bytes):
    header=(ROOT/'kernel/include/linux/bpf_verifier.h').read_text()
    live=(ROOT/'kernel/kernel/bpf/liveness.c').read_text()
    # Compile the actual pure bitmap functions, with only allocation and Linux
    # type shims. This harness makes no BPF acceptance decision.
    types=header[header.index('#define BPF_HALF_REG_SIZE'):header.index('#define BPF_REGMASK_ARGS')]
    types+=definition(live,'struct per_frame_masks')+';\n'
    (tmp_path/'mask_types.h').write_text(types)
    functions='static const spis_t all_stack_slots=SPIS_ALL;\n'
    functions+=definition(live,'static int mark_stack_read(')
    functions+=definition(live,'static int record_stack_access_off(')
    (tmp_path/'mask_functions.h').write_text(functions)
    executable=tmp_path/'masks'
    subprocess.run(['clang-18','-std=gnu11','-O2','-fno-inline','-fstack-usage',
                    '-Wframe-larger-than=512','-Werror',f'-DMAX_BPF_STACK={stack_bytes}',
                    '-I'+str(tmp_path),str(ROOT/'runtime/tests/verifier_stack_masks.c'),
                    '-o',str(executable)],check=True,capture_output=True,text=True)
    subprocess.run([executable],check=True)
