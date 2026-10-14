// SPDX-License-Identifier: GPL-2.0-only
// Two completed copies do not permit publication while a third object refuses.
{
 poison_target();rt_binprm_request probe={};probe.object=2;probe.hold=2;call(probe);failures+=probe.status!=1;
 rt_binprm_record old_before[3];rt_binprm_record_v2 new_before[3];
 for(unsigned object=0;object<3;++object){old_before[object]=old_value(object);new_before[object]=new_value(object);}
 expect(invoke(RT_RUNTIME_MIG_BEGIN,next,0,1),-EINVAL,"partial declared root inventory refuses");++refusals;
 auto token=begin();copy(token,2);auto result=invoke(RT_RUNTIME_MIG_COPY,next,token,0,2);
 expect(result,-ERANGE,"third object reference refuses after two copies");++refusals;++pointer_refusals;
 failures+=data.migration.transaction.cursor.completed!=2;
 expect(invoke(RT_RUNTIME_MIG_PUBLISH,next,token),-EAGAIN,"third refused object prevents publication");++refusals;
 std::ofstream raw("/output/objects-pointer-raw.csv",std::ios::app);
 if(trial==0)raw<<"trial,object,result,completed,old_before,new_before,old_after,new_after\n";
 for(unsigned object=0;object<3;++object){auto a=old_value(object);auto b=new_value(object);raw<<trial<<','<<object<<','<<result<<','<<data.migration.transaction.cursor.completed<<','<<hex(&old_before[object],sizeof(a))<<','<<hex(&new_before[object],sizeof(b))<<','<<hex(&a,sizeof(a))<<','<<hex(&b,sizeof(b))<<'\n';
  if(current)failures+=memcmp(&new_before[object],&b,sizeof(b));else failures+=memcmp(&old_before[object],&a,sizeof(a));
  if(object==2){if(next)failures+=memcmp(&new_before[object],&b,sizeof(b));else failures+=memcmp(&old_before[object],&a,sizeof(a));}
 }
 expect(invoke(RT_RUNTIME_MIG_ABORT,next,token),-ECANCELED,"abort partially copied object inventory");
 probe.hold=3;call(probe);failures+=probe.status;
 expect(invoke(RT_RUNTIME_SELECT,next),0,"rebuild after third-object refusal");expect(invoke(RT_RUNTIME_SCAN,0,old),0,"fresh complete-inventory drain");
 observe(trial,"partial_objects_refused_and_cleared");preserve_pending(trial,"partial_objects_preserve_input");
}
