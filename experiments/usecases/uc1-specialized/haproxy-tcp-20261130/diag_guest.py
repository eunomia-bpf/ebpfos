"""Diagnostic guest driver: repeated concurrent accept bursts through HAProxy under the published component."""
import os,struct,subprocess,sys,time
import haproxy_guest as H
from redis_bpf import bpf,map_open

def burst(index):
 # One burst: 32 connections to HAProxy (4 accepting threads) and 32 to the Native neighbour,
 # alternating keep-alive and Connection: close (the latter makes every request an accept4).
 extra=['-H','Connection: close'] if index%2 else []
 base=['wrk','-t4','-c32','-d1s']+extra
 procs=[subprocess.Popen(base+['http://127.0.0.1:%d/'%port],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL) for port in (8080,8081)]
 return [p.wait() for p in procs]

def main():
 iteration=int(sys.argv[1]);bursts=int(sys.argv[2])
 try:os.unlink('/sys/fs/bpf/uc_px_count')
 except OSError:pass
 prog=H.install();H.control(True)
 print('DIAG_ITER_START',iteration,flush=True)
 try:
  for index in range(bursts):
   codes=burst(index)
   if any(codes):print('DIAG_WRK_RC',iteration,index,codes,flush=True)
  print('DIAG_ITER_DONE',iteration,flush=True)
 finally:
  H.control(False)
  fd=map_open('uc_px_sock')
  try:bpf(9,struct.pack('5I',fd,prog,38,0,0))
  finally:os.close(fd)
  os.close(prog)
  try:os.unlink('/sys/fs/bpf/uc_px_count')
  except OSError:pass

main()
