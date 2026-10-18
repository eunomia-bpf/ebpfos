"""Retained recipes keep their ABI and source; new L1 units get distinct Kbuild identities."""
import importlib.util,tempfile,unittest,subprocess
from pathlib import Path
spec=importlib.util.spec_from_file_location('image_builder',Path(__file__).with_name('build_image.py'))
builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder)

class SupportRecipes(unittest.TestCase):
 def test_linux_separate_link_input_participates_without_duplication(self):
  base=Path('/configured')
  objects=builder.dependency_objects(base,['/configured/a.o'])
  self.assertEqual(objects,['/configured/a.o','/configured/init/version-timestamp.o'])
  self.assertEqual(builder.dependency_objects(base,objects),objects)
 def test_separate_object_replay_refreshes_its_header_layout(self):
  linker_path=Path(__file__).resolve().parents[2]/'tools/componentizer/native_set/relink_registered_image.py'
  spec=importlib.util.spec_from_file_location('registered_linker',linker_path)
  linker=importlib.util.module_from_spec(spec);spec.loader.exec_module(linker)
  with tempfile.TemporaryDirectory()as directory:
   root=Path(directory);base=root/'base';old=root/'old';source=root/'frozen'
   for tree,fields in [(old,'int value;'),(source,'int value; long added;')]:
    (tree/'include').mkdir(parents=True);(tree/'init').mkdir()
    (tree/'include/layout.h').write_text('struct shared { '+fields+' };\n')
    (tree/'init/version-timestamp.c').write_text('#include <layout.h>\nunsigned extent(void){return sizeof(struct shared);}\n')
   self.recipe(base,'init/version-timestamp',old,'init/version-timestamp.c')
   (base/'include').mkdir();target=root/'fresh.o'
   command=builder.support_command(base,source,old,'init/version-timestamp',target)
   subprocess.run(command,cwd=base,check=True,capture_output=True)
   ir=subprocess.check_output(['llvm-dis-18',target,'-o','-'],text=True)
   self.assertIn('ret i32 16',ir)
   original=base/'init/version-timestamp.o';original.write_bytes(b'old')
   self.assertEqual(linker.link_object(base,'init/version-timestamp.o',[]),original)
   self.assertEqual(linker.link_object(base,'init/version-timestamp.o',[str(original)+'='+str(target)]),target)
   with self.assertRaisesRegex(RuntimeError,'missing replacement'):
    linker.link_object(base,'init/version-timestamp.o',[str(original)+'='+str(root/'absent.o')])
 def recipe(self,base,stem,source,tail):
  path=base/str(Path(stem).parent)/('.'+Path(stem).name+'.o.cmd');path.parent.mkdir(parents=True,exist_ok=True)
  path.write_text('saved := clang-18 -Wp,-MMD,old.d -mno-red-zone -flto -I./include -I'+str(source/'include')+' -DKBUILD_MODFILE=\'"'+stem+'"\' -DKBUILD_BASENAME=\'"'+Path(stem).name+'"\' -DKBUILD_MODNAME=\'"'+Path(stem).name+'"\' -D__KBUILD_MODNAME='+Path(stem).name+' -c -o '+stem+'.o '+str(source/tail)+'\n')
 def test_new_unit_uses_configured_flags_with_its_own_identity(self):
  with tempfile.TemporaryDirectory()as directory:
   root=Path(directory);base=root/'base';old=root/'old';source=root/'frozen'
   self.recipe(base,'kernel/ebpfos/native_set',old,'kernel/ebpfos/native_set.c')
   args=builder.support_command(base,source,old,'kernel/ebpfos/task_views',root/'task.o')
   self.assertIn('-mno-red-zone',args);self.assertIn('-flto',args)
   self.assertIn('-I'+str(base/'include'),args);self.assertIn('-I'+str(source/'include'),args)
   self.assertIn('-DKBUILD_MODFILE="kernel/ebpfos/task_views"',args)
   self.assertIn('-D__KBUILD_MODNAME=task_views',args)
   self.assertFalse(any('native_set'in a or a.startswith('-Wp,')for a in args))
   self.assertEqual(args[args.index('-o')+1],str(root/'task.o'))
   self.assertEqual(args[-1],str(source/'kernel/ebpfos/task_views.c'))
 def test_retained_assembly_source_is_not_changed_to_c(self):
  with tempfile.TemporaryDirectory()as directory:
   root=Path(directory);base=root/'base';old=root/'old';source=root/'frozen'
   self.recipe(base,'arch/x86/entry/entry_64',old,'arch/x86/entry/entry_64.S')
   args=builder.support_command(base,source,old,'arch/x86/entry/entry_64',root/'entry.o')
   self.assertEqual(args[-1],str(source/'arch/x86/entry/entry_64.S'))
   self.assertIn('-D__KBUILD_MODNAME=entry_64',args)

if __name__=='__main__':unittest.main()
