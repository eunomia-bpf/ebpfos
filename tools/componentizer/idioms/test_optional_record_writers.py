"""Host diagnostics for optional memory; stock execution is measured by WK."""

import subprocess

import tempfile

from pathlib import Path

HERE = Path(__file__).resolve().parent

SOURCE = r'''
struct record { unsigned word; void *opaque; };
struct other { unsigned word; void *opaque; };
struct tagged { unsigned word __attribute__((btf_decl_tag("owner"))); };
struct record fallback;
extern const struct record immutable;
struct other different;
static __thread struct record cpu;
struct record *saved;
__attribute__((noinline)) void yes_guard(struct record *p,unsigned n) { if(p)p->word=n; }
void yes_default(struct record *p,unsigned n) { if(!p)p=&fallback; p->word=n; }
__attribute__((noinline)) void no_required(struct record *p,unsigned n);
void yes_forward(struct record *p,unsigned n) { if(p)no_required(p,n); }
void yes_clear(struct record *p) { if(p)p->opaque=0; }
__attribute__((noinline)) void no_required(struct record *p,unsigned n) { p->word=n; }
void no_immutable(struct record *p,unsigned n) { if(!p)p=(struct record *)&immutable; p->word=n; }
void no_different(struct record *p,unsigned n) { if(!p)p=(struct record *)&different; p->word=n; }
void no_cpu(struct record *p,unsigned n) { if(!p)p=&cpu; p->word=n; }
void no_escape(struct record *p,unsigned n) { if(!p)return; saved=p; p->word=n; }
void no_const(const struct record *p,unsigned n) { if(p)((struct record *)p)->word=n; }
void no_owned(struct tagged *p,unsigned n) { if(p)p->word=n; }
void no_tagged(struct record *p __attribute__((btf_decl_tag("arg:untrusted"))),unsigned n) { if(p)p->word=n; }
void no_interior(struct record *p,unsigned n) { if((char *)p+4!=(char *)0)p->word=n; }
void no_outside(struct record *p,unsigned n) { if(p)((unsigned *)p)[8]=n; }
void no_dereference(struct record *p,unsigned n) { if(p)*(unsigned *)p->opaque=n; }
'''


def main():
    global directory, flags, work
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        flags = subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags',
            '--libs', 'core', 'irreader', 'analysis', 'transformutils', '--system-libs'], text=True).split()
        subprocess.run(['clang++-18', '-O2', *flags, '-std=c++17', HERE/'test_optional_record_writers.cpp',
            '-I'+str(HERE.parents[2]/'kernel/tools/lib'), '-I'+str(HERE.parents[2]/'kernel/tools/include'),
            '-l:libbpf.so.1', '-lelf', '-lz', '-lzstd', '-o', work/'test'], check=True)
        (work/'source.c').write_text(SOURCE)
        subprocess.run(['clang-18', '-O2', '-g', '-fno-delete-null-pointer-checks', '-emit-llvm',
            '-c', work/'source.c', '-o', work/'source.bc'], check=True)
        subprocess.run([work/'test', work/'source.bc'], check=True)
