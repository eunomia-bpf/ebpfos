"""Retain the installed controller's published statistics, with their topic types."""
import argparse
import json
import signal
import time
import gzip
import math
import struct
from pathlib import Path


def summarize(path,period_us=1000):
    """Read controller capture timestamps and its own microsecond execution timer."""
    opener=gzip.open if str(path).endswith('.gz') else open
    with opener(path,'rt') as stream:rows=[json.loads(line) for line in stream]
    marks={row['event']:row['realtime_ns'] for row in rows if 'event' in row}
    names={row['message']['names_version']:row['message']['names'] for row in rows
           if row.get('topic')=='/controller_manager/statistics/names'}
    samples={};publisher_errors={}
    # Prefer full messages, then fill any missing captures from their values
    # stream using the producer's own names-version and attempt counter.
    for topic in ('/controller_manager/statistics/full','/controller_manager/statistics/values'):
        for row in rows:
            if row.get('topic')!=topic:continue
            message=row['message'];stamp=message['header']['stamp']
            timestamp=stamp['sec']*10**9+stamp['nanosec']
            if marks and not marks.get('start',0)<=timestamp<=marks.get('end',2**63):continue
            values=({item['name']:item['value'] for item in message['statistics']} if 'statistics' in message else
                    dict(zip(names.get(message['names_version'],[]),message['values'])))
            attempt=values.get('topic_stats.~/statistics.publish_async_attempts')
            total=values.get('controller_manager.total_time')
            if attempt is None or total is None or not math.isfinite(total):continue
            samples.setdefault(int(attempt),dict(stamp_ns=timestamp,total_us=total))
            for key,value in values.items():
                if 'publish_async_failures' in key or 'publish_buffer_full_errors' in key:
                    publisher_errors[key]=max(value,publisher_errors.get(key,0))
    ordered=sorted(samples.items());times=[row['total_us'] for _,row in ordered]
    intervals=[(b['stamp_ns']-a['stamp_ns'])/1000 for (aseq,a),(bseq,b) in zip(ordered,ordered[1:]) if bseq==aseq+1]
    def distribution(values):
        values=sorted(values)
        if not values:return dict(samples=0)
        return dict(samples=len(values),min=min(values),median=values[(len(values)-1)//2],
            p99=values[math.ceil(.99*len(values))-1],p999=values[math.ceil(.999*len(values))-1],max=max(values))
    return dict(period_us=period_us,window='signalled workload interval' if marks else 'entire captured diagnostic',
        phase_marks=marks,execution_us=distribution(times),inter_completion_us=distribution(intervals),
        observed_execution_over_period=sum(value>period_us for value in times),
        first_attempt=ordered[0][0] if ordered else None,last_attempt=ordered[-1][0] if ordered else None,
        missing_attempts=(ordered[-1][0]-ordered[0][0]+1-len(ordered)) if ordered else None,
        skipped_completion_intervals=sum(bseq!=aseq+1 for (aseq,_),(bseq,_) in zip(ordered,ordered[1:])),
        publisher_errors=publisher_errors,nonmonotonic_completion_timestamps=sum(value<=0 for value in intervals),
        percentile_method='nearest rank',
        measurement='controller_manager.total_time: sum of its read/update/write steady-clock timings in microseconds; '
            'source Statistics header stamps measure observed inter-completion intervals; excludes sleep from execution time',
        source='https://github.com/ros-controls/ros2_control/blob/5.18.1/controller_manager/src/controller_manager.cpp')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',required=True)
    parser.add_argument('--input',type=Path)
    parser.add_argument('--dry-run',action='store_true')
    parser.add_argument('--all-topics',action='store_true',help='untimed schema discovery of redundant full/introspection streams')
    args=parser.parse_args()
    if args.input:
        if args.dry_run:print(json.dumps(dict(input=str(args.input),out=args.out,guest=False,build=False)));return
        result=summarize(args.input);Path(args.out).write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result));return
    import rclpy
    from rclpy.qos import QoSProfile
    from rosidl_runtime_py.utilities import get_message
    from rosidl_runtime_py.convert import message_to_ordereddict
    from rclpy.serialization import deserialize_message
    rclpy.init();node=rclpy.create_node('retained_controller_statistics')
    stopping=False;subscriptions={};counts={};discovery=[];marks=[];topic_ids={};schemas=[]
    def stop(signum,frame):
        nonlocal stopping
        stopping=True
    signal.signal(signal.SIGINT,stop);signal.signal(signal.SIGTERM,stop)
    for number,event in ((signal.SIGUSR1,'start'),(signal.SIGUSR2,'end')):
        signal.signal(number,lambda signum,frame,e=event:marks.append(dict(event=e,
            realtime_ns=time.time_ns(),monotonic_ns=time.monotonic_ns())))
    # Keep the middleware's serialized message during the measurement. JSON
    # conversion runs after the observer stops, so it does not drop cycles
    # while formatting redundant field names in the subscriber callback.
    capture=args.out+'.cdr'
    with open(capture,'wb') as stream:
        def receive(topic,kind,message):
            counts[topic]=counts.get(topic,0)+1
            stream.write(struct.pack('<QII',time.monotonic_ns(),topic_ids[topic,kind],len(message))+message)
        def discover():
            topics=node.get_topic_names_and_types()
            discovery.append(dict(monotonic_ns=time.monotonic_ns(),topics=topics))
            for topic,kinds in topics:
                if args.all_topics:
                    if 'statistics' not in topic and 'introspection_data' not in topic:continue
                elif topic not in ('/controller_manager/statistics/names','/controller_manager/statistics/values'):continue
                for kind in kinds:
                    key=topic,kind
                    if key in subscriptions:continue
                    # Match the offered topic's actual QoS, including latched
                    # name tables, rather than assuming a controller schema.
                    offers=node.get_publishers_info_by_topic(topic)
                    qos=offers[0].qos_profile if offers else QoSProfile(depth=100)
                    qos.depth=max(qos.depth,100)
                    topic_ids[key]=len(schemas);schemas.append(dict(topic=topic,type=kind,
                        reliability=int(qos.reliability),durability=int(qos.durability),depth=qos.depth))
                    subscriptions[key]=node.create_subscription(get_message(kind),topic,
                        lambda message,t=topic,k=kind:receive(t,k,message),qos,raw=True)
        node.create_timer(.5,discover)
        while rclpy.ok() and not stopping:
            rclpy.spin_once(node,timeout_sec=.1)
            while marks:
                mark=marks.pop(0);payload=json.dumps(mark).encode()
                stream.write(struct.pack('<QII',mark['monotonic_ns'],2**32-1,len(payload))+payload)
    node.destroy_node()
    if rclpy.ok():rclpy.shutdown()
    with open(args.out+'.topics.json','w') as stream:json.dump(schemas,stream,indent=2)
    with open(capture,'rb') as source,open(args.out,'w') as stream:
        while header:=source.read(16):
            timestamp,index,length=struct.unpack('<QII',header);payload=source.read(length)
            if index==2**32-1:row=json.loads(payload)
            else:
                schema=schemas[index];message=deserialize_message(payload,get_message(schema['type']))
                row=dict(monotonic_ns=timestamp,topic=schema['topic'],type=schema['type'],
                    message=message_to_ordereddict(message))
            stream.write(json.dumps(row)+'\n')
    with open(args.out+'.summary.json','w') as stream:
        json.dump(dict(message_counts=counts,discovery=discovery),stream,indent=2)


if __name__=='__main__':main()
