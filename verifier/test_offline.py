"""Standalone negative/positive controls; the shared pytest adapter supplies inputs."""
import argparse
import json
from pathlib import Path
import subprocess

SOURCE = r"""
struct item { int value; };
struct other { long value; };
struct cell { struct item *pointer; unsigned value, other; };
extern void acquire(struct cell *);
extern void release(struct cell *);
extern void retain(struct item *);
extern void drop(struct item *);
void update(struct cell *p, unsigned x) {
  acquire(p);
  p->value=x&7;
  release(p);
}
void pointer_store(struct cell *p, struct item *q) { p->pointer=q; }
void null_store(struct cell *p) { p->pointer=0; }
void reference(struct item *p) { retain(p); drop(p); }
unsigned pure(unsigned x) { return x&7; }
void bulk(struct cell *p, struct cell *q) { __builtin_memcpy(p,q,sizeof(*p)); }
unsigned atomic(unsigned *p) { return __atomic_fetch_add(p,1,5); }
"""

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--binary",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    out=args.out.resolve()
    out.mkdir(parents=True,exist_ok=True)
    def module(label,source):
        path=out/(label+".c")
        path.write_text(source)
        target=path.with_suffix(".bc")
        subprocess.run(["clang-18","-O1","-g","-fno-inline","-emit-llvm","-c",str(path),"-o",str(target)],check=True)
        return target
    baseline=module("original",SOURCE)
    rows=[]
    def scan(label,subject,old=baseline):
        destination=out/(label+".jsonl")
        cmd=[str(args.binary.resolve()),"--input",str(subject),"--output",str(destination)]
        if old:cmd+=["--original",str(old)]
        subprocess.run(cmd,check=True)
        return {r["function"]:r for r in map(json.loads,destination.read_text().splitlines())}
    same=scan("same",baseline)
    assert same["null_store"]["typed_pointer_stores"]["violated"]==0, same["null_store"]
    assert same["null_store"]["typed_pointer_stores"]["checked"]==1, same["null_store"]
    assert same["pointer_store"]["typed_pointer_stores"]["violated"]==0, same["pointer_store"]
    assert same["pointer_store"]["typed_pointer_stores"]["checked"]==1, same["pointer_store"]
    assert same["update"]["relative_effects"]["allowed"], same["update"]
    rows.append(dict(case="identical-source",passed=True))
    for label,source,function in [
        ("new-field",SOURCE.replace("p->value=x&7;","p->other=x&7;"),"update"),
        ("drop-lock",SOURCE.replace("  acquire(p);","").replace("  release(p);",""),"update"),
        ("drop-reference",SOURCE.replace("retain(p); drop(p);","retain(p);"),"reference"),
        ("changed-caller-contract",SOURCE.replace("unsigned pure(unsigned x)","unsigned pure(unsigned long x)"),"pure"),
    ]:
        result=scan(label,module(label,source))
        assert not result[function]["relative_effects"]["allowed"], (label,result[function])
        if label=="new-field":assert result[function]["write_authority"]["violated"]>0
        rows.append(dict(case=label,passed=True))
    bad=scan("bad-pointer",module("bad-pointer",SOURCE.replace(
        "struct item *q) { p->pointer=q;", "struct other *q) { p->pointer=(struct item *)q;")))
    assert bad["pointer_store"]["typed_pointer_stores"]["violated"]>0, bad["pointer_store"]
    rows.append(dict(case="forged-pointer-pointee",passed=True))
    missing=scan("missing-original",baseline,None)
    assert missing["update"]["relative_effects"]["reason"]=="original_version_unavailable"
    assert missing["update"]["write_authority"]["status"]=="unresolved"
    assert same["bulk"]["data_koperations"]["unresolved"]>0
    assert same["atomic"]["data_koperations"]["unresolved"]>0
    rows.append(dict(case="missing-evidence-never-passes",passed=True))
    mismatch=SOURCE + """
__attribute__((noinline)) void typed_target(struct item *p) { p->value++; }
void typed_caller(struct other *p) { typed_target((struct item *)p); }
"""
    mismatch_rows=scan("global-pointee",module("global-pointee",mismatch),None)
    assert mismatch_rows["typed_caller"]["global_contracts"]["violated"]>0, mismatch_rows["typed_caller"]
    rows.append(dict(case="global-source-pointee-contract",passed=True))
    removed=scan("removed-export",module("removed-export",SOURCE.replace(
        "unsigned pure(unsigned x)", "unsigned changed_export(unsigned x)")))
    assert removed["pure"]["relative_effects"]["reason"]=="original_export_removed", removed["pure"]
    rows.append(dict(case="removed-global-export",passed=True))
    graph = "\n".join("struct record%d;" % i for i in range(16))
    graph += "\n" + "\n".join(
        "struct record%d { struct record%d *left, *right; };" % (i,(i+1)%16)
        for i in range(16))
    graph += """
void graph_store(struct record0 **slot,struct record0 *value) {
  struct record0 *local=value;
  asm volatile("" : : "r"(&local) : "memory");
  *slot=local;
}
"""
    graph_rows=scan("recursive-type-graph",module("recursive-type-graph",graph),None)
    assert "graph_store" in graph_rows
    rows.append(dict(case="shared-recursive-type-graph",passed=True))
    # Multi-file changes must match source modules, never a Cartesian product.
    from offline import subjects
    pair_root=out/"pairing"/"real-fixes"/"change"/"current-admission"
    for role,file in (("old-0","a.c"),("old-1","b.c"),("new-3","a.c"),("new-4","b.c")):
        directory=pair_root/role
        directory.mkdir(parents=True,exist_ok=True)
        ir=directory/"source.ll"
        ir.write_text('source_filename = "/kernel/'+file+'"\n'
                      'target triple = "x86_64-unknown-linux-gnu"\n'
                      'define i32 @body() { ret i32 0 }\n')
        subprocess.run(["llvm-as-18",str(ir),"-o",str(directory/"source.bc")],check=True)
    paired=list(subjects(out/"pairing",None,True,args.binary.resolve()))
    assert len(paired)==2,paired
    assert all(new is not None and old is not None for _,new,old in paired),paired
    rows.append(dict(case="source-module-pairing",passed=True))
    (out/"results.json").write_text(json.dumps(rows,indent=2)+"\n")
    print(json.dumps(dict(passed=len(rows),cases=rows)))

if __name__=="__main__":
    main()
