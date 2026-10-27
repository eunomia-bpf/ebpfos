"""Hold the integrity workload across one synchronous guest controller."""
import csv
import gzip


def launch(command):
    return ('/bin/busybox mkfifo /tmp/native-pressure-ready\n'
            'RT_WORKLOAD_READY_FD=3 /native-pressure 3>/tmp/native-pressure-ready '
            '> /output/pressure.stdout 2> /output/pressure.stderr &\n'
            'pressure_pid=$!\n'
            'echo "$pressure_pid" > /output/pressure.pid\n'
            '/bin/busybox dd if=/tmp/native-pressure-ready of=/output/pressure.ready bs=8 count=1 2>/output/pressure-ready.stderr\n'
            'echo $? > /output/pressure-ready.rc\n'+command+
            '/bin/busybox touch /tmp/rt-native-stop\n'
            'wait "$pressure_pid"\necho $? > /output/pressure.rc\n')


def report(out, arm):
    def read(name):
        return gzip.decompress((out/arm/(name+'.gz')).read_bytes())
    assert read('pressure-ready.rc').strip()==b'0'
    assert read('pressure.rc').strip()==b'0'
    ready=read('pressure.ready')
    assert len(ready)==8 and int.from_bytes(ready,'little',signed=True)==int(read('pressure.pid'))
    row,=list(csv.reader(read('pressure.stdout').decode().splitlines()))
    assert row[0]=='native-pressure' and int(row[1])>0 and row[2]=='0'
    return int(row[1])
