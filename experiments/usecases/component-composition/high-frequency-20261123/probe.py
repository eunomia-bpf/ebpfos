"""Guest-only getpid completion gaps, in the same monotonic clock as trace mono."""
import argparse
import json
import os
import signal
import time


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scope',choices=['selected','peer'],required=True)
    parser.add_argument('--seconds',type=float,required=True)
    parser.add_argument('--interval-ms',type=float,default=1)
    parser.add_argument('--timer-ms',type=float,default=100)
    parser.add_argument('--dry-run',action='store_true')
    args=parser.parse_args()
    if args.dry_run:
        print(json.dumps(dict(scope=args.scope,seconds=args.seconds,interval_ms=args.interval_ms,timer_ms=args.timer_ms,build=False)))
        return
    fired=0
    def alarm(*_):
        nonlocal fired
        fired+=1
    signal.signal(signal.SIGALRM,alarm)
    if args.timer_ms>0:signal.setitimer(signal.ITIMER_REAL,args.timer_ms/1000,args.timer_ms/1000)
    end=time.monotonic()+args.seconds
    previous=time.monotonic_ns()
    while time.monotonic()<end:
        os.getpid()
        now=time.monotonic_ns()
        print(json.dumps(dict(kind='probe',time_ns=now,start_ns=previous,end_ns=now,
            scope=args.scope,pid=os.getpid(),interval_ms=args.interval_ms,timer_fired=fired)))
        previous=now
        time.sleep(args.interval_ms/1000)
    signal.setitimer(signal.ITIMER_REAL,0)


if __name__=='__main__':main()
