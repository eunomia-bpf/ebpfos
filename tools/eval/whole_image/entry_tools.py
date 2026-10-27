"""Build the existing component entry tools; retain their small source closure."""
from concurrent.futures import ThreadPoolExecutor
import gzip,json,os,shlex,shutil,subprocess,tarfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
def build(work,out,compiler,jobs=4,selected_tools=None,source_root=None,source_revision=None):
    root=Path(source_root).resolve()if source_root is not None else ROOT
    work.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True);source=work/'source';source.mkdir(exist_ok=True);tools=work/'tools';tools.mkdir(exist_ok=True)
    census='tools/eval'if(root/'tools/eval/whole_image').is_dir()else'tools/whole_image'
    paths=subprocess.check_output(['rg','--files','tools/componentizer','tools/ownership',census,'runtime','experiments/rt-live','experiments/wk-whole-kernel','kernel/tools/include','kernel/tools/lib','kernel/tools/arch','kernel/kernel/ebpfos'],cwd=root,text=True).splitlines()
    selected=[p for p in paths if (Path(p).suffix in {'.h','.cpp','.c','.py','.inc','.def','.sh'} or Path(p).name=='commands.json')]+['tools/rt.py']
    if(root/'tools/kvm_guest').is_dir():
        selected += [str(p.relative_to(root)) for p in sorted((root/'tools/kvm_guest').iterdir()) if p.is_file() and p.suffix in {'.py','.c'}]
    elif(root/'tools/kvm_guest.py').exists():selected.append('tools/kvm_guest.py')
    if (root/'tools/compiler.py').is_file():selected.append('tools/compiler.py')
    with tarfile.open(out/'source.tar.gz','w:gz')as archive:
        for name in selected:
            p=source/name;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(root/name,p);archive.add(p,arcname=name,recursive=False)
    flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all'],text=True))
    def command(item):
        name,unit,plugin=item;args=['clang++-18','-O2',*flags,'-std=c++17','-fexceptions','-I'+str(source/'kernel/tools/lib'),'-I'+str(source/'kernel/tools/include')]
        if plugin:args+=['-shared','-fPIC','-Wl,-z,defs']
        args+=[str(source/'tools/componentizer/component_link'/unit),str(source/'tools/ownership/btf_model.cpp'),'-l:libbpf.so.1','-lelf','-lz','-o',str(tools/name)]
        q=subprocess.run(args,capture_output=True);(out/(name+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,returncode=q.returncode)).encode()+b'\n'+q.stdout+q.stderr));q.check_returncode()
    tasks=[('entry-abi','entry_abi.cpp',False),('entry-points','entry_points.cpp',False),('register-entry','register_entry.cpp',False),('export-abi','export_abi.cpp',False),('library-audit','library_audit.cpp',False),('prepare.so','elf_prepare.cpp',True),('image-link','image_link.cpp',False),('field-relocate','field_relocate.cpp',False),('compiled-imports','compiled_imports.cpp',False)]
    if selected_tools is not None:tasks=[item for item in tasks if item[0]in selected_tools]
    with ThreadPoolExecutor(max_workers=jobs)as pool:list(pool.map(command,tasks))
    for name,target in [('driver','driver'),('field-tool','field-tool'),('storage.so','kernel-globals.so'),('publication.so','types.so'),('null.so','null-checks.so'),('bounds.so','global-bounds.so'),('percpu.so','percpu-bounds.so'),('linker','linker')]:
        link=tools/name
        if not link.exists():link.symlink_to(compiler.resolve()/target)
    data=dict(work=str(work.resolve()),source=str(source.resolve()),tools=str(tools.resolve()),compiler_tools=str(compiler.resolve()),selected_tools=[item[0]for item in tasks],tool_source_revision=source_revision or subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip())
    (out/'tools.json.gz').write_bytes(gzip.compress(json.dumps(data).encode()));return data
def main():
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--compiler',type=Path,required=True);p.add_argument('--jobs',type=int,default=4);a=p.parse_args();print(json.dumps(build(a.work,a.out,a.compiler,a.jobs)))
