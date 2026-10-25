"""Cold selector controls; host evidence is not compiled-kernel execution."""
import pathlib,subprocess,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parents[2]
class PolicySelection(unittest.TestCase):
 def test_measured_choices_and_incomplete_pilots(self):
  source=r'''
#include "runtime/link/include/policy_selection.h"
#include <assert.h>
#include <stdio.h>
int main(void){
 struct rt_policy_sample rows[]={{0,1,100},{0,1,110},{0,2,80},{0,2,90},
                               {1,1,10},{1,1,20},{1,2,80},{1,2,90}};
 struct rt_policy_choice c={};unsigned checks=0;
 assert(!rt_policy_choose(rows,8,0,2,&c)&&c.policy==2&&c.samples==2&&c.median==85);++checks;
 assert(!rt_policy_choose(rows,8,1,2,&c)&&c.policy==1&&c.samples==2&&c.median==15);++checks;
 c.policy=17;assert(rt_policy_choose(rows,8,1,3,&c)==-ENODATA&&c.policy==17);++checks;
 assert(rt_policy_choose(rows,8,2,2,&c)==-ENODATA);++checks;
 assert(rt_policy_choose(rows,0,0,2,&c)==-EINVAL);++checks;
 assert(rt_policy_choose(rows,8,0,0,&c)==-EINVAL);++checks;
 struct rt_policy_sample tie[]={{0,2,7},{0,1,7}};
 assert(!rt_policy_choose(tie,2,0,2,&c)&&c.policy==1);++checks;
 struct rt_policy_sample wide[]={{0,1,UINT64_MAX},{0,1,UINT64_MAX-2}};
 assert(!rt_policy_choose(wide,2,0,1,&c)&&c.median==UINT64_MAX-1);++checks;
 puts("policy-selection,8,0-errors");return checks!=8;
}
'''
  with tempfile.TemporaryDirectory()as directory:
   d=pathlib.Path(directory);(d/'test.c').write_text(source)
   subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-I'+str(ROOT),str(d/'test.c'),'-o',str(d/'test')],check=True,capture_output=True)
   result=subprocess.run([str(d/'test')],check=True,capture_output=True,text=True)
   self.assertEqual(result.stdout,'policy-selection,8,0-errors\n')
if __name__=='__main__':unittest.main()
