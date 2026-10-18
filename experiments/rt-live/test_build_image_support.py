"""Retained recipes keep their ABI and source; new L1 units get distinct Kbuild identities."""
import importlib.util,tempfile,unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location('image_builder',Path(__file__).with_name('build_image.py'))
builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder)

class SupportRecipes(unittest.TestCase):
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
