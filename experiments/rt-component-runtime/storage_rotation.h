// SPDX-License-Identifier: GPL-2.0-only
// Private failure inputs and observations; product C owns every descriptor.
unsigned absent_rotations=0,rotation_acquire_failures=0,rotation_close_failures=0,rotation_stale=0;
std::ofstream rotations("/output/storage-rotation.csv"),rotation_meta("/output/storage-rotation-meta.csv"),rotation_times("/output/storage-rotation-timings.csv");
rotations<<"trial,event,generation,owner,handle,spare_handle,binding,closed,result,old_live,current_live,spare_live,source_calls,input_storage,execution_storage,complete_mm_storage\n";
rotation_meta<<"trial,event,map_id,current_fd,spare_fd,old_fd,current_map_id,spare_map_id\n";
rotation_times<<"trial,rotate_ns\n";
auto rotate_absent_storage=[&](unsigned trial){
 auto original=data.storage;auto waiting=data.arrivals[0];auto slot=data.slots[0];auto before_owner=data.storage_owner;
 std::vector<unsigned char> before(owned_extent);if(compiled){auto blob=owned[current];blob.fd=original.fd;blob.read(before.data(),before.size());}else rt_vm_reference_snapshot(before.data());
 auto record=[&](const char *event,long long result){
  read();auto &spare=data.storage_replacement;bool old_live=fcntl(original.fd,F_GETFD)>=0;
  bool current_live=data.storage.handle && fcntl(data.storage.fd,F_GETFD)>=0;
  bool spare_live=spare.handle && fcntl(spare.fd,F_GETFD)>=0;
  rotations<<trial<<','<<event<<','<<data.domain.inventory.generation<<','<<data.storage_owner.next_handle<<','<<data.storage.handle<<','<<spare.handle<<','<<data.domain.binding.code_version<<','<<data.domain.binding.closed<<','<<result<<','<<old_live<<','<<current_live<<','<<spare_live<<','<<calls;
  auto hex=[&](const void *pointer,unsigned count){rotations<<',';auto *bytes=(const unsigned char *)pointer;static const char digits[]="0123456789abcdef";for(unsigned i=0;i<count;++i)rotations<<digits[bytes[i]>>4]<<digits[bytes[i]&15];};
  hex(&data.arrivals[0],sizeof(data.arrivals[0]));hex(&data.slots[0],sizeof(data.slots[0]));
  std::vector<unsigned char> mm(owned_extent);if(compiled){auto blob=owned[current];blob.fd=data.storage.fd;blob.read(mm.data(),mm.size());}else rt_vm_reference_snapshot(mm.data());hex(mm.data(),mm.size());rotations<<'\n';rotations.flush();
  failures+=memcmp(&waiting,&data.arrivals[0],sizeof(waiting)) || memcmp(&slot,&data.slots[0],sizeof(slot)) || mm!=before || data.domain.binding.code_version || !data.domain.binding.closed || !current_live || map_id(data.storage.fd)!=original.map_id;
  rotation_meta<<trial<<','<<event<<','<<original.map_id<<','<<data.storage.fd<<','<<(spare.handle?(int)spare.fd:-1)<<','<<original.fd<<','<<map_id(data.storage.fd)<<','<<(spare_live?map_id(spare.fd):0)<<'\n';rotation_meta.flush();
 };
 record("waiting_object_without_code",0);
 expect(invoke(RT_REF_STORAGE_ROTATE,0,original.handle+10000),-116,"stale rotation preserves current reference");++rotation_stale;
 failures+=memcmp(&original,&data.storage,sizeof(original)) || data.storage_owner.next_handle!=before_owner.next_handle || data.storage_replacement.handle;record("stale_rotation_refuses",-116);
 expect(invoke(RT_REF_ROTATE_MISSING,0,original.handle),-2,"missing map acquisition leaves rotation unchanged");++rotation_acquire_failures;
 failures+=memcmp(&original,&data.storage,sizeof(original)) || data.storage_owner.next_handle!=before_owner.next_handle || data.storage_replacement.handle;record("acquisition_failure_keeps_old_reference",-2);
 expect(invoke(RT_REF_ROTATE_CAPACITY,0,original.handle),-75,"exhausted private owner copy refuses before acquisition");++rotation_acquire_failures;
 failures+=memcmp(&original,&data.storage,sizeof(original)) || data.storage_owner.next_handle!=before_owner.next_handle || data.storage_replacement.handle;record("capacity_failure_keeps_old_reference",-75);
 expect(invoke(RT_REF_ROTATE_CLOSE_FAILURE,0,original.handle),-9,"invalid descriptor copy leaves acquired spare owned");++rotation_close_failures;++storage_acquisitions;
 failures+=memcmp(&original,&data.storage,sizeof(original)) || data.storage_owner.next_handle!=before_owner.next_handle+1 || data.storage_replacement.handle!=data.storage_owner.next_handle || data.storage_replacement.map_id!=original.map_id;
 auto spare=data.storage_replacement;record("close_failure_retains_visible_spare",-9);
 expect(invoke(RT_REF_STORAGE_ROTATE,0,original.handle),-16,"occupied spare cannot be overwritten");
 failures+=memcmp(&spare,&data.storage_replacement,sizeof(spare)) || memcmp(&original,&data.storage,sizeof(original));record("occupied_spare_refuses_retry",-16);
 expect(invoke(RT_REF_ROTATE_DISCARD,0,spare.handle),0,"release failed rotation's retained spare");++storage_releases;
 failures+=data.storage_replacement.handle || fcntl(spare.fd,F_GETFD)>=0;record("failed_rotation_spare_released",0);
 expect(invoke(RT_REF_ROTATE_DISCARD,0,spare.handle),-116,"duplicate spare release refuses");++rotation_stale;record("duplicate_spare_release_refuses",-116);
 auto started=std::chrono::steady_clock::now();expect(invoke(RT_REF_STORAGE_ROTATE,0,original.handle),0,"rotate sole object reference under inventory writer");
 auto elapsed=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-started).count();++absent_rotations;++storage_acquisitions;++storage_releases;
 failures+=data.storage.handle!=before_owner.next_handle+2 || data.storage_owner.next_handle!=data.storage.handle || data.storage_replacement.handle || data.storage.fd==original.fd || fcntl(original.fd,F_GETFD)>=0;record("replacement_published_after_old_close",0);
 auto fresh=data.storage;expect(invoke(RT_REF_STORAGE_RELEASE,0,original.handle),-116,"old handle cannot close replacement descriptor");++rotation_stale;
 failures+=memcmp(&fresh,&data.storage,sizeof(fresh));record("stale_release_preserves_replacement",-116);
 expect(invoke(RT_REF_DATA_REMOVE,0,original.handle),-116,"old data-removal handle cannot close replacement");++rotation_stale;record("old_removal_handle_refuses",-116);
 expect(invoke(RT_REF_DATA_REMOVE,0,fresh.handle),-116,"old scan names the previous storage ownership");++rotation_stale;record("old_scan_refuses_fresh_handle",-116);
 expect(invoke(RT_REF_DATA_SCAN),-16,"fresh scan still sees waiting input after rotation");
 constexpr unsigned pending_inputs=
#ifdef RT_RUNTIME_PARKING
  2;
#else
  1;
#endif
 failures+=data.data_scan.storage_handle!=fresh.handle || data.data_scan.pending!=pending_inputs || data.data_scan.executions.blockers;
 expect(invoke(RT_REF_DATA_REMOVE,0,fresh.handle),-16,"rotation does not cancel object-associated input");record("fresh_scan_preserves_waiting_object",-16);
 rotation_times<<trial<<','<<elapsed<<'\n';rotation_times.flush();
};
