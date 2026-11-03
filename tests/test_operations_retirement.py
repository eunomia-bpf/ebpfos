"""Exercise actual operations-map retirement with a controlled stack backend."""
from pathlib import Path
import subprocess


def test_operations_wait_for_stack_drain(tmp_path):
    root = Path(__file__).resolve().parents[1]
    text = (root / 'kernel/kernel/ebpfos/operations.c').read_text()
    start = text.index('static void operations_release(')
    body = text[start:text.index('static u64 operations_memory(', start)]
    source = tmp_path / 'retirement.c'
    source.write_text(r'''#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
typedef unsigned u32;
struct work_struct {int unused;};
struct delayed_work {struct work_struct work;};
struct bpf_map {int unused;};
struct ebpfos_operations {
 struct bpf_map map; struct delayed_work release; bool ready;
 u32 field_count; void **programs; void *code, *module, *types, *fields, *table, *user;
};
#define HZ 100
#define container_of(p,t,m) ((t *)((char *)(p)-offsetof(t,m)))
#define to_delayed_work(p) container_of(p,struct delayed_work,work)
#define INIT_DELAYED_WORK(p,f) ((void)(p),(void)(f))
static unsigned schedules, scans, programs, code, modules, types, frees;
static unsigned last_delay;
static bool busy;
static void schedule_delayed_work(struct delayed_work *work, unsigned delay)
{ (void)work; ++schedules; last_delay=delay; }
static bool operations_contains(void *owner, unsigned long ip)
{ (void)owner; (void)ip; return true; }
static int ebpfos_code_quiescent(bool (*contains)(void *,unsigned long),void *owner)
{ assert(contains==operations_contains && owner); ++scans; return busy; }
#define bpf_prog_put(p) ((void)(p),++programs)
#define bpf_entry_code_put(p) ((void)(p),++code)
#define module_put(p) ((void)(p),++modules)
#define btf_put(p) ((void)(p),++types)
#define kvfree(p) ((void)(p),++frees)
#define kfree(p) ((void)(p),++frees)
''' + body + r'''
int main(void)
{
 int first,second; void *entries[]={&first,NULL,&second};
 struct ebpfos_operations ops={.ready=true,.field_count=3,.programs=entries};
 operations_free(&ops.map);
 assert(schedules==1 && last_delay==0 && !programs && !scans);
 busy=true; operations_release(&ops.release.work);
 assert(schedules==2 && last_delay==HZ/10 && scans==1 && !programs && !frees);
 busy=false; operations_release(&ops.release.work);
 assert(scans==2 && schedules==2 && programs==2 && code==1 && modules==1 && types==1 && frees==5);
 ops.ready=false; busy=true; operations_release(&ops.release.work);
 assert(scans==2 && schedules==2 && programs==4 && frees==10);
 return 0;
}
''')
    binary = tmp_path / 'retirement'
    subprocess.run(['clang-18', '-std=gnu11', '-O2', '-Wall', '-Wextra', '-Werror',
                    source, '-o', binary], check=True)
    subprocess.run([binary], check=True)
