"""Read the retained wrk cumulative histogram without stopping the client."""
import array,math,os,struct,time
class Wrk:
 def __init__(self,pid,address):
  self.fd=os.open('/proc/'+str(pid)+'/mem',os.O_RDONLY);self.address=address;self.previous=[];self.last=None
 def sample(self):
  start=time.monotonic();pointer=struct.unpack('Q',os.pread(self.fd,8,self.address))[0]
  if not pointer:return None
  count,limit,low,high=struct.unpack('4Q',os.pread(self.fd,32,pointer))
  length=min(limit,high+1) if high<limit else 0
  bins=array.array('Q',os.pread(self.fd,8*length,pointer+32));delta=[]
  for i,value in enumerate(bins):
   change=value-(self.previous[i]if i<len(self.previous)else 0)
   if change:delta.append((i,change))
  stop=time.monotonic();now=(start+stop)/2;total=sum(v for i,v in delta);target=math.ceil(total*.99);acc=0;p99=None
  for i,v in delta:
   acc+=v
   if acc>=target and total>0:p99=i/1000;break
  result=dict(monotonic=now,seconds=now-self.last if self.last is not None else None,completed_latency_samples=total,p99_ms=p99,histogram_count=count,histogram_sum=sum(bins),read_ms=(stop-start)*1000,delta_bins=delta)
  if self.last is not None:result['requests_per_second']=total/(now-self.last)
  self.previous=bins;self.last=now;return result
 def close(self):os.close(self.fd)
