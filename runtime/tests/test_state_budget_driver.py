"""The focused budget driver keeps unsafe programs load-only."""
import ctypes
from pathlib import Path
import subprocess


def test_extended_state_budget_driver(tmp_path):
    from tests.toolchain import libbpf
    library = libbpf()
    source = Path(__file__).resolve().parents[1] / 'measure/state_budget_load.c'
    # Interpose the BPF syscalls so the host test checks instruction creation
    # and the execution guard without loading or executing an unsafe program.
    stub = tmp_path / 'stub.c'
    stub.write_text(r'''
#include <bpf/bpf.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
unsigned bound, tested, baseline, overflow;
int bpf_prog_load(enum bpf_prog_type t, const char *n, const char *l,
 const struct bpf_insn *i, size_t count, struct bpf_prog_load_opts *o) {
 bound=i[4].imm;
 if(baseline) {
  strcpy(o->log_buf,overflow?"The sequence of 65537 jumps is too complex.":
   "The sequence of 32769 jumps is too complex.");
  errno=E2BIG;return -1;
 }
 if(i[5].code == (BPF_LDX|BPF_DW|BPF_MEM)) {
  strcpy(o->log_buf,"invalid read from stack");errno=EACCES;return -1;
 }
 return 12345;
}
int bpf_prog_test_run_opts(int fd, struct bpf_test_run_opts *o) {
 tested++;o->retval=7;return 0;
}
FILE *fopen(const char *p,const char *m) { return tmpfile(); }
#define main budget_main
#include "DRIVER"
#undef main
unsigned check_driver(int mode) {
 bound=tested=0;baseline=mode>=2;overflow=mode==3;
 char *argv[]={"driver",mode==3?"--extended-overflow":mode==2?"--extended-baseline":
  mode==1?"--extended-invalid":"--extended"};
 int rc=budget_main(2,argv);
 return rc || bound!=(mode==3?70000:40000) || tested!=(mode==0?1:0);
}
'''.replace('DRIVER', str(source)))
    obj = tmp_path / 'driver.so'
    subprocess.run(['cc', '-shared', '-fPIC', '-Wl,-Bsymbolic',
                    '-I' + str(library.parent.parent / 'uapi'),
                    '-I' + str(source.parents[2] / 'kernel/tools/lib'),
                    str(stub), '-o', str(obj)], check=True)
    driver = ctypes.CDLL(str(obj))
    assert driver.check_driver(0) == 0
    assert driver.check_driver(1) == 0

    assert driver.check_driver(2) == 0
    assert driver.check_driver(3) == 0
