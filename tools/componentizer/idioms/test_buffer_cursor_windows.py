#!/usr/bin/env python3
"""Host source-proof diagnostics; no admission or kernel execution claim."""
import argparse
import csv
import gzip
from pathlib import Path
import subprocess


def loop(*, step=8, decrement=-8, guard="ugt", threshold=7, initial="%n",
         backpointer="%advanced", backcount="%next", reverse=False, width=64):
    p = f"[ %base, %entry ], [ {backpointer}, %again ]"
    if reverse:
        p = f"[ {backpointer}, %again ], [ %base, %entry ]"
    return f"""define i64 @case(ptr %base, i64 %n) {{
entry:
  %enough = icmp {guard} i64 %n, {threshold}
  br i1 %enough, label %loop, label %exit
loop:
  %left = phi i64 [ {initial}, %entry ], [ {backcount}, %again ]
  %cursor = phi ptr {p}
  %value = load i{width}, ptr %cursor, align 1
  br label %again
again:
  %advanced = getelementptr i8, ptr %cursor, i64 {step}
  %next = add i64 %left, {decrement}
  %more = icmp {guard} i64 %next, {threshold}
  br i1 %more, label %loop, label %exit
exit:
  ret i64 0
}}
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("runner", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--real", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    cases = {
        "constant_step": (loop(), True),
        "edge_order": (loop(reverse=True), True),
        "byte_step": (loop(step=1, decrement=-1, threshold=0, width=8), True),
        "wrong_step": (loop(step=9), False),
        "underflow_step": (loop(decrement=-9), False),
        "matching_underflow": (loop(step=9, decrement=-9), False),
        "wrong_initial": (loop(initial="0"), False),
        "wrong_back_pointer": (loop(backpointer="%base"), False),
        "wrong_back_count": (loop(backcount="%n"), False),
        "signed_positive_guard": (loop(guard="sgt"), True),
        "signed_small_guard": (loop(guard="slt"), False),
        "weak_guard": (loop(threshold=6), False),
        "too_wide_access": (loop(width=128), False),
        "negative_step": (loop(step=-8, decrement=8), False),
    }
    # A prior upper bound changes LVI's cyclic range. The actual unsigned
    # branch edge must still supply the lower bound; the cap supplies none.
    for name, body, expected in [
        ("capped_step", loop(), True),
        ("capped_underflow", loop(step=9, decrement=-9), False),
        ("capped_weak_guard", loop(threshold=6), False),
    ]:
        body = body.replace("entry:\n", "entry:\n  %cap = icmp ugt i64 %n, 64\n  br i1 %cap, label %exit, label %guard\nguard:\n")
        body = body.replace("%entry ]", "%guard ]")
        cases[name] = body, expected
    rows=[]
    def check(name, command, expected):
        result=subprocess.run(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        with gzip.open(args.output / f"{name}.log.gz", "wt") as stream:
            stream.write(result.stdout)
        actual=result.returncode==0
        rows.append((name,"proved" if expected else "refused",result.returncode,actual==expected))
        if result.returncode not in (0,1) or actual!=expected:
            raise AssertionError(f"{name}: expected {expected}, return {result.returncode}\n{result.stdout}")
    for name,(body,expected) in cases.items():
        path=args.output / f"{name}.ll"
        path.write_text('target datalayout = "e-p:64:64"\n'+body)
        check(name,[str(args.runner),str(path),"case","0","1","reads"],expected)
    for base,kind in [(0,"stores"),(1,"reads")]:
        command=[str(args.runner),str(args.real),"copy_from_kernel_nofault",str(base),"2",kind]
        check(f"real_{kind}",command,True)
        # A mismatched destination step affects stores; source loads use their
        # own independent cursor and correctly remain unaffected.
        for mutation in ["underflow","matching-underflow","signed-guard"] + (["wrong-step"] if base==0 else []):
            check(f"real_{kind}_{mutation}",command+[mutation],False)
    with (args.output/"controls.csv").open("w",newline="") as stream:
        writer=csv.writer(stream);writer.writerow(["case","expected","exit_status","matched"]);writer.writerows(rows)
    print(f"{len(rows)} source controls matched; host diagnostics only")


if __name__=="__main__":
    main()
