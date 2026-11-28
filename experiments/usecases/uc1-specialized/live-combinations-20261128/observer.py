"""Live cumulative histogram reads from the retained client binaries."""
import array,math,os,struct,time
class Histogram:
 def __init__(self,pid):
  self.fd=os.open('/proc/'+str(pid)+'/mem',os.O_RDONLY);self.previous=[];self.last=None;self.last_completed=None
 def sample(self):
  start=time.monotonic();data=self.capture()
  if data is None:return None
  bins,count,completed=data;delta=[]
  for i,value in enumerate(bins):
   change=value-(self.previous[i]if i<len(self.previous)else 0)
   if change:delta.append((i,change))
  stop=time.monotonic();now=(start+stop)/2;total=sum(v for i,v in delta);target=math.ceil(total*.99);acc=0;p99=None
  for i,v in delta:
   acc+=v
   if acc>=target and total>0:p99=self.value(i)/1000;break
  result=dict(monotonic=now,seconds=now-self.last if self.last is not None else None,completed_latency_samples=total,p99_ms=p99,histogram_count=count,histogram_sum=sum(bins),client_completed=completed,read_ms=(stop-start)*1000,delta_bins=delta)
  if self.last is not None:
   result['requests_per_second']=(completed-self.last_completed)/(now-self.last) if completed is not None else total/(now-self.last)
  self.previous=bins;self.last=now;self.last_completed=completed;return result
 def close(self):os.close(self.fd)
class Wrk(Histogram):
 def __init__(self,pid,address):super().__init__(pid);self.address=address
 def capture(self):
  pointer=struct.unpack('Q',os.pread(self.fd,8,self.address))[0]
  if not pointer:return None
  count,limit,low,high=struct.unpack('4Q',os.pread(self.fd,32,pointer));length=min(limit,high+1) if high<limit else 0
  return array.array('Q',os.pread(self.fd,8*length,pointer+32)),count,None
 def value(self,i):return i
class RedisHDR(Histogram):
 def __init__(self,pid,layout):super().__init__(pid);self.layout=layout
 def capture(self):
  t=self.layout['types'];config=os.pread(self.fd,t['config']['size'],self.layout['config_address']);cf=t['config']['fields'];pointer=struct.unpack_from('Q',config,cf['latency_histogram'])[0]
  if not pointer:return None
  completed=struct.unpack_from('i',config,cf['requests_finished'])[0];raw=os.pread(self.fd,t['hdr_histogram']['size'],pointer);f=t['hdr_histogram']['fields']
  self.unit=struct.unpack_from('i',raw,f['unit_magnitude'])[0];self.halfmag=struct.unpack_from('i',raw,f['sub_bucket_half_count_magnitude'])[0];self.half=struct.unpack_from('i',raw,f['sub_bucket_half_count'])[0]
  length=struct.unpack_from('i',raw,f['counts_len'])[0];count=struct.unpack_from('q',raw,f['total_count'])[0];counts=struct.unpack_from('Q',raw,f['counts'])[0];normal=struct.unpack_from('i',raw,f['normalizing_index_offset'])[0]
  bins=array.array('q',os.pread(self.fd,8*length,counts))
  if normal:bins=bins[-normal:]+bins[:-normal]
  return bins,count,completed
 def value(self,i):
  bucket=(i>>self.halfmag)-1;sub=(i&(self.half-1))+self.half
  if bucket<0:sub-=self.half;bucket=0
  return (sub<<(bucket+self.unit))+(1<<(bucket+self.unit))-1
