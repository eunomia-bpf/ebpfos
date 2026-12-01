"""Build source-effect inputs and native versions from full Linux C units."""
import gzip,json,sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
from runtime.native.native_build import compiler_command
from .pipeline import emit, codegen_flags


def compile_units(*,build,recipe,units,work,out,run):
 sources=[];effects=[]
 for name,text in units:
  source=work/(name+'.c');source.write_text(text);sources.append(source)
  frontend=work/(name+'.frontend.bc');effect=work/(name+'.bc');effects.append(effect)
  run(name+'-source',[*compiler_command(recipe),'-fno-discard-value-names','-Xclang','-disable-llvm-passes','-emit-llvm','-c',source,'-o',frontend],cwd=build)
  run(name+'-source-locals',['opt-18','-passes=sroa,mem2reg,simplifycfg',frontend,'-o',effect])
  for path in [source,frontend,effect]:(out/(path.name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
 return sources,effects


def compile_callbacks(*,effects,root,driver,btf,work,out,run,entry_section='raw_tp/rt_callback_load',prefix_name='callback',native_file_input=False,native_entry_contracts=False,codegen='llc-18'):
 """Use LLVM extraction and the shared load driver; stock admission is later.

 This direct LLVM path retains the declared C ABI. Unsupported instructions,
 imports and pointer contracts must still pass code generation and the kernel.
 The load driver's diagnostic buffers confer no native pointer authority.
 Native entry contracts are opt-in: the shared compiler compares the complete
 source layout with that entry and emits a checked caller precondition.
 """
 out.mkdir(parents=True,exist_ok=True)
 objects=[]
 for index,source in enumerate(effects):
  prefix=work/(prefix_name+'-'+str(index));selected=prefix.with_suffix('.root.bc')
  optimized=prefix.with_suffix('.optimized.bc');load=prefix.with_suffix('.load.bc');obj=prefix.with_suffix('.o')
  run(prefix.name+'-extract',['llvm-extract-18','--func='+root,source,'-o',selected])
  run(prefix.name+'-optimize',['opt-18','-passes=default<O2>',selected,'-o',optimized])
  run(prefix.name+'-driver',[driver,'--input',optimized,'--entry',root,'--entry-section',entry_section,'--zero-unused-inputs','--native-export-names','--btf',btf,'--out',load,*(['--native-file-input'] if native_file_input else []),*(['--native-entry-contracts'] if native_entry_contracts else [])])
  names=run(prefix.name+'-names',[driver,'--input',load,'--source-names','--out','/dev/null'])
  compiled=dict(line.split('\t') for line in names.decode().splitlines())[root]
  emit(out,load,obj,codegen=codegen,flags=codegen_flags('v3'),name=prefix.name+'-object')
  for path in [selected,optimized,load,obj]:(out/(path.name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
  objects.append(dict(object=str(obj),program='__wk_load_test',compiled_function=compiled))
 return objects


def build_versions(*,source_tree,build,recipe,root,module,units,work,out,run,pahole,native_ir=None):
 sources,effects=compile_units(build=build,recipe=recipe,units=units,work=work,out=out,run=run)
 extractor=work/'native-version';run('native-tool',['python3', ROOT/'tools/compiler.py', 'component-link', 'build-native-version',extractor])
 roots=work/'roots.txt';roots.write_text('\n'.join([root] if isinstance(root,str) else root)+'\n');module_work=work/'versions'
 run('native-build',[sys.executable,'-m','runtime.native.native_build','--build',build,'--source-tree',source_tree,'--recipe',recipe,'--extractor',extractor,'--out',module_work,'--roots',roots,'--module',module,'--pahole',pahole,*(['--native-ir',native_ir] if native_ir else []),*[word for path in sources for word in ['--source',path]]])
 versions=json.loads((module_work/'versions.json').read_text())['versions']
 for path in module_work.iterdir():
  if path.suffix in ['.json','.gz','.ko','.bc']:
   (out/('native-'+path.name+('' if path.suffix=='.gz' else '.gz'))).write_bytes(path.read_bytes() if path.suffix=='.gz' else gzip.compress(path.read_bytes()))
 run('native-symbols',['llvm-nm-18','-S','--size-sort',module_work/(module+'.ko')])
 return module_work,versions,effects
