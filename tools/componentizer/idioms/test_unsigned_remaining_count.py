#!/usr/bin/env python3
"""Read-only host proof controls; no KVM/admission/execution claim."""
import argparse
import csv
import gzip
from pathlib import Path
import subprocess

SOURCE = '''target triple = "x86_64-unknown-linux-gnu"
declare i1 @next_fault()
define i64 @identity(i64 %n) { ret i64 %n }
define i64 @divide(i64 %n) { %r=udiv i64 %n,3
 ret i64 %r }
define i64 @guarded(i64 %n) {
 %ok=icmp uge i64 %n,8
 br i1 %ok,label %sub,label %done
sub: %r=sub i64 %n,8
 ret i64 %r
done: ret i64 %n }
define i64 @underflow(i64 %n) { %r=sub i64 %n,1
 ret i64 %r }
define i64 @increase(i64 %n) { %r=add i64 %n,1
 ret i64 %r }
define i64 @signed_divide(i64 %n) { %r=sdiv i64 %n,3
 ret i64 %r }
define i64 @decreasing(i64 %n,i1 %fault) {
entry: br label %loop
loop: %left=phi i64 [%n,%entry],[%next,%step]
 %zero=icmp eq i64 %left,0
 br i1 %zero,label %done,label %access
access: %fault_now=call i1 @next_fault()
 br i1 %fault_now,label %done,label %step
step: %next=sub i64 %left,1
 br label %loop
done: ret i64 %left }
define i64 @wrapping_loop(i64 %n,i1 %fault) {
entry: br label %loop
loop: %left=phi i64 [%n,%entry],[%next,%step]
 %fault_now=call i1 @next_fault()
 br i1 %fault_now,label %done,label %step
step: %next=sub i64 %left,1
 br label %loop
done: ret i64 %left }
define i64 @growing_loop(i64 %n,i1 %fault) {
entry: br label %loop
loop: %left=phi i64 [%n,%entry],[%next,%step]
 %fault_now=call i1 @next_fault()
 br i1 %fault_now,label %done,label %step
step: %next=add i64 %left,1
 br label %loop
done: ret i64 %left }
define i64 @narrow_guarded(i64 %n,i1 %fault) {
entry: %low=trunc i64 %n to i32
 br label %loop
loop: %left=phi i32 [%low,%entry],[%next,%step]
 %enough=icmp uge i32 %left,8
 br i1 %enough,label %access,label %done
access: %fault_now=call i1 @next_fault()
 br i1 %fault_now,label %done,label %step
step: %next=sub i32 %left,8
 br label %loop
done: %wide=zext i32 %left to i64
 ret i64 %wide }
define i64 @narrow_wrapping(i64 %n,i1 %fault) {
entry: %low=trunc i64 %n to i32
 br label %loop
loop: %left=phi i32 [%low,%entry],[%next,%step]
 %fault_now=call i1 @next_fault()
 br i1 %fault_now,label %done,label %step
step: %next=sub i32 %left,8
 br label %loop
done: %wide=zext i32 %left to i64
 ret i64 %wide }
define i64 @aligned(i64 %n,i64 %address) {
 %large=icmp uge i64 %n,64
 br i1 %large,label %copy,label %done
copy: %a=add i64 %address,8
 %b=and i64 %a,-8
 %step=sub i64 %b,%address
 %r=sub i64 %n,%step
 ret i64 %r
done: ret i64 %n }
define i64 @unguarded_alignment(i64 %n,i64 %address) {
 %a=add i64 %address,8
 %b=and i64 %a,-8
 %step=sub i64 %b,%address
 %r=sub i64 %n,%step
 ret i64 %r }
define i64 @wrong_phi(i64 %n,i1 %which) {
 %plus=add i64 %n,1
 br i1 %which,label %a,label %b
a: br label %join
b: br label %join
join: %r=phi i64 [%n,%a],[%plus,%b]
 ret i64 %r }
define i64 @positive_bootstrap(i64 %n,i1 %fault) {
entry: %positive=icmp ne i64 %n,0
 br i1 %positive,label %loop,label %empty
loop: %left=phi i64 [%n,%entry],[%next,%step]
 %fault_now=call i1 @next_fault()
 br i1 %fault_now,label %done,label %step
step: %next=sub i64 %left,1
 br label %loop
done: ret i64 %left
empty: ret i64 0 }
define i64 @wrong_counter_guard(i64 %n,i1 %fault) {
entry: br label %loop
loop: %left=phi i64 [%n,%entry],[%next,%step]
 %zero=icmp eq i64 %n,0
 br i1 %zero,label %done,label %access
access: %fault_now=call i1 @next_fault()
 br i1 %fault_now,label %done,label %step
step: %next=sub i64 %left,1
 br label %loop
done: ret i64 %left }
define i64 @wrong_ne_guard(i64 %n,i1 %fault) {
entry: br label %loop
loop: %left=phi i64 [%n,%entry],[%next,%step]
 %more=icmp ne i64 %left,1
 br i1 %more,label %access,label %done
access: %fault_now=call i1 @next_fault()
 br i1 %fault_now,label %done,label %step
step: %next=sub i64 %left,1
 br label %loop
done: ret i64 %left }
define i64 @swapping_bad_state(i64 %n,i1 %fault) {
entry: %too_big=add i64 %n,1
 br label %loop
loop: %left=phi i64 [%n,%entry],[%other,%step]
 %other=phi i64 [%too_big,%entry],[%left,%step]
 %fault_now=call i1 @next_fault()
 br i1 %fault_now,label %done,label %step
step: br label %loop
done: ret i64 %left }
define i64 @low_word_guard(i64 %n,i1 %fault) {
entry: br label %loop
loop: %left=phi i64 [%n,%entry],[%next,%step]
 %low=trunc i64 %left to i32
 %positive=icmp ne i32 %low,0
 br i1 %positive,label %access,label %done
access: %fault_now=call i1 @next_fault()
 br i1 %fault_now,label %done,label %step
step: %next=sub i64 %left,1
 br label %loop
done: ret i64 %left }
define i64 @zero_extended(i64 %n) {
 %low=trunc i64 %n to i32
 %wide=zext i32 %low to i64
 ret i64 %wide }
define i64 @sign_extended(i64 %n) {
 %low=trunc i64 %n to i32
 %wide=sext i32 %low to i64
 ret i64 %wide }
declare i64 @unknown(i64)
define i64 @unchecked_call(i64 %n) {
 %r=call i64 @unknown(i64 %n)
 ret i64 %r }
define i64 @masked_counter_growth(i64 %n,i1 %fault) {
entry: br label %loop
loop: %left=phi i64 [%n,%entry],[%next,%step]
 %low=trunc i64 %left to i32
 %positive=icmp ne i32 %low,0
 br i1 %positive,label %access,label %done
access: %fault_now=call i1 @next_fault()
 br i1 %fault_now,label %done,label %step
step: %next=add i64 %left,1
 br label %loop
done: ret i64 %left }
'''

def main():
    parser=argparse.ArgumentParser(__doc__)
    parser.add_argument('--runner',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--real-ir',type=Path,required=True)
    args=parser.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    source=args.out/'controls.ll';source.write_text(SOURCE)
    cases={name:True for name in ('identity','divide','guarded','decreasing','narrow_guarded','aligned',
                                 'low_word_guard','zero_extended')}
    cases.update({name:False for name in ('underflow','increase','signed_divide','wrapping_loop',
                                        'growing_loop','narrow_wrapping','unguarded_alignment','wrong_phi',
                                        'positive_bootstrap','wrong_counter_guard','wrong_ne_guard',
                                        'swapping_bad_state','sign_extended','unchecked_call','masked_counter_growth')})
    rows=[]
    def check(name,path,function,expected,mode=None):
        argv=[str(args.runner.resolve()),str(path.resolve()),function,'0']
        if mode:argv.append(mode)
        result=subprocess.run(argv,capture_output=True,text=True)
        with gzip.open(args.out/(name+'.log.gz'),'wt') as out:out.write(result.stdout+result.stderr)
        assert result.returncode in (0,1),(name,result.returncode,result.stderr)
        proven=result.returncode==0
        rows.append(dict(case=name,expected=int(expected),proved=int(proven)))
        assert proven==expected,(name,result.stdout,result.stderr)
    for name,expected in cases.items():check(name,source,name,expected)
    check('real-rep',args.real_ir,'rep_movs_alternative',True)
    for mode in ('byte-underflow','word-underflow','alignment-underflow','wrong-word-scale','unbound-rep'):
        check('real-'+mode,args.real_ir,'rep_movs_alternative',False,mode)
    with (args.out/'controls.csv').open('w') as out:
        writer=csv.DictWriter(out,fieldnames=('case','expected','proved'));writer.writeheader();writer.writerows(rows)
    print('UNSIGNED_REMAINING_HOST cases='+str(len(rows))+' real=1 all_expected=1')

if __name__=='__main__':main()
