"""Retain the installed controller's published statistics, with their topic types."""
import argparse
import json
import signal
import time


def main():
    import rclpy
    from rclpy.qos import QoSProfile
    from rosidl_runtime_py.utilities import get_message
    from rosidl_runtime_py.convert import message_to_ordereddict
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',required=True)
    args=parser.parse_args()
    rclpy.init();node=rclpy.create_node('retained_controller_statistics')
    stopping=False;subscriptions={};counts={};discovery=[]
    def stop(signum,frame):
        nonlocal stopping
        stopping=True
    signal.signal(signal.SIGINT,stop);signal.signal(signal.SIGTERM,stop)
    with open(args.out,'w') as stream:
        def receive(topic,kind,message):
            counts[topic]=counts.get(topic,0)+1
            stream.write(json.dumps(dict(monotonic_ns=time.monotonic_ns(),topic=topic,
                type=kind,message=message_to_ordereddict(message)))+'\n')
        def discover():
            topics=node.get_topic_names_and_types()
            discovery.append(dict(monotonic_ns=time.monotonic_ns(),topics=topics))
            for topic,kinds in topics:
                if 'statistics' not in topic and 'introspection_data' not in topic:continue
                for kind in kinds:
                    key=topic,kind
                    if key in subscriptions:continue
                    # Match the offered topic's actual QoS, including latched
                    # name tables, rather than assuming a controller schema.
                    offers=node.get_publishers_info_by_topic(topic)
                    qos=offers[0].qos_profile if offers else QoSProfile(depth=100)
                    qos.depth=max(qos.depth,100)
                    subscriptions[key]=node.create_subscription(get_message(kind),topic,
                        lambda message,t=topic,k=kind:receive(t,k,message),qos)
        node.create_timer(.5,discover)
        while rclpy.ok() and not stopping:rclpy.spin_once(node,timeout_sec=.1)
    with open(args.out+'.summary.json','w') as stream:
        json.dump(dict(message_counts=counts,discovery=discovery),stream,indent=2)
    node.destroy_node()
    if rclpy.ok():rclpy.shutdown()


if __name__=='__main__':main()
