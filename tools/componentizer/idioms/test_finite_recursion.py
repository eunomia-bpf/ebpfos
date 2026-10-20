#!/usr/bin/env python3
"""Constant recursive edges: source effects, dynamic cycles and debug owners."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--plugin', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    receipts = []

    def run(args):
        q = subprocess.run(list(map(str, args)), capture_output=True, text=True)
        receipts.append(dict(argv=list(map(str, args)), rc=q.returncode,
                             stdout=q.stdout, stderr=q.stderr))
        assert q.returncode == 0, receipts[-1]
        return q.stdout, q.stderr

    source = '#include <stdint.h>\nvolatile uint64_t observed;\n'
    names = []
    for width in [8, 16, 32, 64]:
        name = 'finite' + str(width); names.append(name)
        source += ('__attribute__((noinline,visibility("hidden"))) uint64_t ' + name +
                   '(uint64_t x, uint' + str(width) + '_t n) { '
                   'observed = observed*3 + x; if(n < 8) return ' + name +
                   '(x ^ 73, 8) + x + n; return x*17 + n; }\n')
    source += ('__attribute__((noinline,visibility("hidden"))) uint64_t dynamic(uint64_t x,uint64_t n) '
               '{ observed += x; if(n) return dynamic(x+1,n-1)^x; return x; }\n'
               '__attribute__((noinline,visibility("hidden"))) uint64_t unbounded(uint64_t x,uint64_t n) '
               '{ observed += x; if(n<8) return unbounded(x+1,0)^x; return x; }\n')
    source += ('__attribute__((noinline,visibility("hidden"))) uint64_t sccB(uint64_t,uint64_t);\n'
               '__attribute__((noinline,visibility("hidden"))) uint64_t sccA(uint64_t x,uint64_t n) '
               '{ observed+=x; if(n==1) return sccB(x^13,n)+3; if(n<8) return sccA(x+1,8)^x; return x+n; }\n'
               '__attribute__((noinline,visibility("hidden"))) uint64_t sccB(uint64_t x,uint64_t n) '
               '{ observed+=7; if(n<8) return sccA(x^3,8)+n; return x+n; }\n')
    (a.out/'source.c').write_text(source)
    run(['clang-18', '-O1', '-g', '-fno-optimize-sibling-calls', '-emit-llvm', '-c',
         a.out/'source.c', '-o', a.out/'before.bc'])
    _, log = run(['opt-18', '-load-pass-plugin='+str(a.plugin), '-passes=test-finite-recursion,verify',
                  a.out/'before.bc', '-o', a.out/'after.bc'])
    for name in names:
        assert 'FINITE_RECURSION '+name+' ' in log, name
    assert 'FINITE_RECURSION sccA ' in log and 'caller=sccB' in log
    for name in ['dynamic', 'unbounded']:
        assert 'FINITE_RECURSION '+name+' ' not in log, name
    # A second invocation must not create another copy or change source work.
    _, repeat = run(['opt-18', '-load-pass-plugin='+str(a.plugin), '-passes=test-finite-recursion,verify',
                     a.out/'after.bc', '-o', a.out/'repeat.bc'])
    assert 'FINITE_RECURSION' not in repeat
    driver = '#include <stdint.h>\n#include <stdio.h>\nextern volatile uint64_t observed;\n'
    names += ['sccA', 'sccB']
    for width, name in zip([8, 16, 32, 64, 64, 64], names):
        driver += 'extern uint64_t '+name+'(uint64_t,uint'+str(width)+'_t);\n'
    driver += 'int main(void){ for(unsigned i=0;i<1024;i++){ uint64_t x=(uint64_t)i*0x9e3779b97f4a7c15ULL;\n'
    for name in names:
        driver += ('observed=0; uint64_t r_'+name+'='+name+'(x,i); '
                   'printf("%llu:%llu\\n",(unsigned long long)r_'+name+', (unsigned long long)observed);\n')
    driver += '} return 0;}\n'; (a.out/'driver.c').write_text(driver)
    outputs = []
    for arm in ['before', 'after']:
        run(['clang-18', '-O2', a.out/(arm+'.bc'), a.out/'driver.c', '-o', a.out/arm])
        outputs.append(run([a.out/arm])[0])
    assert outputs[0] == outputs[1]
    controls = {
        'musttail': ('', '%r = musttail call i64 @root(i64 0)'),
        'bundle': ('', '%r = call i64 @root(i64 0) [ "deopt"(i32 0) ]'),
        'convergent': ('convergent', '%r = call i64 @root(i64 0)'),
        'noduplicate': ('noduplicate', '%r = call i64 @root(i64 0)'),
    }
    for name, (attribute, call) in controls.items():
        text = ('define hidden i64 @root(i64 %n) '+attribute+' { %c=icmp eq i64 %n,0\n'
                'br i1 %c,label %base,label %again\nbase: ret i64 17\nagain: '+call+'\nret i64 %r }\n')
        (a.out/(name+'.ll')).write_text(text)
        _, log = run(['opt-18', '-load-pass-plugin='+str(a.plugin), '-passes=test-finite-recursion,verify',
                      a.out/(name+'.ll'), '-disable-output'])
        assert 'FINITE_RECURSION' not in log, name
    poison = ('define hidden i64 @root(i64 %n) { %c=icmp eq i64 %n,0\n'
              'br i1 %c,label %base,label %again\nbase: br i1 poison,label %a,label %b\n'
              'a: ret i64 1\nb: ret i64 2\nagain: %r=call i64 @root(i64 0)\nret i64 %r }\n')
    (a.out/'poison.ll').write_text(poison)
    _, log = run(['opt-18', '-load-pass-plugin='+str(a.plugin), '-passes=test-finite-recursion,verify',
                  a.out/'poison.ll', '-disable-output'])
    assert 'FINITE_RECURSION' not in log
    returned = ('define hidden i64 @root(i64 returned %n) { %c=icmp eq i64 %n,0\n'
                'br i1 %c,label %base,label %again\nbase: ret i64 %n\n'
                'again: %r=call i64 @root(i64 returned 0)\n%s=add i64 %r,%n\nret i64 %s }\n')
    (a.out/'returned.ll').write_text(returned)
    text, log = run(['opt-18', '-load-pass-plugin='+str(a.plugin), '-passes=test-finite-recursion,verify',
                     a.out/'returned.ll', '-S', '-o', '-'])
    assert 'FINITE_RECURSION root ' in log
    for line in text.splitlines():
        if '@root.constant.recursion(' in line:
            assert 'returned' not in line, line
    (a.out/'receipts.json').write_text(json.dumps(receipts, indent=2)+'\n')
    summary = dict(host_pairs=6144, positive_functions=7, negative_functions=7,
                   output_sha256=hashlib.sha256(outputs[0].encode()).hexdigest(), kvm=False)
    (a.out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
