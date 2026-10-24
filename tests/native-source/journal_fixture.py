"""Generate a native transaction stress fixture; never whole-image coverage."""
import argparse
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--count', type=int, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--module-generation',type=int,help='Generate changed C bodies for one ordinary native module')
    args = parser.parse_args()
    if args.count < 1:
        parser.error('positive function count required')
    args.out.mkdir(parents=True, exist_ok=True)
    if args.module_generation is not None:
        generation=args.module_generation
        names=['rt_native_original_'+str(i) for i in range(args.count)]
        source=['#include <linux/types.h>','#include <linux/delay.h>']
        for i,name in enumerate(names):
            source.append('unsigned long '+name+'(unsigned long);')
            hold=('if(x==~0UL){msleep_interruptible(120000);return '+str(0xabc001+generation)+';}') if not i else ''
            source.append('__attribute__((__noinline__)) unsigned long '+name+'(unsigned long x){'+hold+'return x+'+str(30000+generation*10000+i)+';}')
        (args.out/'fixture.c').write_text('\n'.join(source)+'\n')
        (args.out/'roots').write_text('\n'.join(names)+'\n')
        return
    source = ['#include <linux/types.h>', '#include <linux/compiler.h>',
              '#include <linux/timekeeping.h>', '#include <linux/delay.h>', '#include <asm/ptrace.h>',
              'static u64 rt_inflight_begin,rt_inflight_end;']
    families = []
    for generation, prefix in enumerate(['original', 'first', 'second']):
        names = ['rt_native_'+prefix+'_'+str(i) for i in range(args.count)]
        families.append(names)
        for i, name in enumerate(names):
            padding = '__attribute__((patchable_function_entry(5)))' if not generation else ''
            source.append('unsigned long '+name+'(unsigned long);')
            hold = ('if(x==~0UL){WRITE_ONCE(rt_inflight_begin,ktime_get_ns());msleep(1000);'
                    'WRITE_ONCE(rt_inflight_end,ktime_get_ns());return '+str(0xabc001+generation)+';}') if not i else ''
            source.append('__attribute__((__noinline__,__no_instrument_function__)) '+padding+
                          ' unsigned long '+name+'(unsigned long x) { '+hold+'return x+'+str(30000+generation*10000+i)+'; }')
        source.append('static unsigned long (*const rt_'+prefix+'[])(unsigned long) __used = {'+','.join(names)+'};')
    source += ['static const void *const rt_entries[] = {'+','.join('(void*)'+n for n in families[0])+'};',
               'const void *const *const ebpfos_native_entry_functions = rt_entries;',
               'const u32 ebpfos_native_entry_function_count = '+str(args.count)+';',
               'static const void *const rt_blacklist[] __used __section("_kprobe_blacklist") = {'+','.join('(void*)'+n for n in families[0])+'};',
               '''long rt_native_dispatch(const struct pt_regs *regs);
long rt_native_dispatch(const struct pt_regs *regs) {
long policy=(int)regs->di; unsigned long total=0;
if(policy==-19002)return ARRAY_SIZE(rt_original);
if(policy==-19003)return rt_original[0](~0UL);
if(policy==-19004)return READ_ONCE(rt_inflight_begin);
if(policy==-19005)return READ_ONCE(rt_inflight_end);
if(policy==-19001){for(unsigned i=0;i<ARRAY_SIZE(rt_original);++i)total+=rt_original[i](7);return total;}
if(policy!=-19000)return -22;
u64 begin=ktime_get_ns();
for(unsigned pass=0;pass<256;++pass)for(unsigned i=0;i<ARRAY_SIZE(rt_original);++i){
unsigned long value=rt_original[i](7);
total+=value;
}
asm volatile("" : "+r"(total));
return ktime_get_ns()-begin;
}''']
    (args.out/'fixture.c').write_text('\n'.join(source)+'\n')
    (args.out/'functions.tsv').write_text(''.join('\t'.join(family[i] for family in families)+'\n' for i in range(args.count)))
    (args.out/'setup.tsv').write_text('__x64_sys_sched_get_priority_max\trt_native_dispatch\trt_native_dispatch\n')


if __name__ == '__main__':
    main()
