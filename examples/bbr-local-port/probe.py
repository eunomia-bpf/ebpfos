import json,socket,sys
from pathlib import Path
phase=sys.argv[1];algorithms={};bytes_sent={}
for port in [8080,8081]:
    with socket.socket() as server:
        server.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
        server.bind(('127.0.0.1',port));server.listen(1)
        with socket.create_connection(('127.0.0.1',port)) as client:
            accepted,_=server.accept()
            with accepted:
                algorithms[str(port)]=accepted.getsockopt(socket.IPPROTO_TCP,socket.TCP_CONGESTION,16).split(b'\0')[0].decode()
                accepted.sendall(b'x'*4096)
                data=b''
                while len(data)<4096:data+=client.recv(4096-len(data))
                assert data==b'x'*4096
                bytes_sent[str(port)]=len(data)
result=dict(phase=phase,algorithms=algorithms,bytes=bytes_sent)
Path('/output/'+phase+'.json').write_text(json.dumps(result)+'\n')
print(json.dumps(result))
