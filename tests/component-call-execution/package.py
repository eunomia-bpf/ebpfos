#!/usr/bin/env python3
"""Build admission records for the focused real component call."""
import argparse, hashlib, pathlib, struct

from elf_image import parse_elf

REALM = bytes.fromhex("43414c4c455845435554494f4e303031")
KERNEL_ABI = bytes.fromhex("30fc0136de419c62cf4a21257c2188d382af4b02a1506865889a8089803df83b")
OBJECT, ROLE, PROVIDER_TYPE, SCHEMA = (0x43414C4C54455354, 0x43414C4C524F4C45,
                                      0x43414C4C50524F56, 0x43414C4C5343484D)
CALL_ABI, IMPORT_ABI = 0x454243414C4C0001, 0x4558494D504F0001
ROOT_ABI, ROOT_SCHEMA = 0x4558524F4F540001, 0x4558524D414E0001
IMPORT_SCHEMA, PUBLISHER_TYPE = 0x4558494D414E0001, 0x4558525055420001
EMPTY = hashlib.sha256(b"").digest()

def h(label): return hashlib.sha256(label.encode()).digest()
def p16(b, o, v): struct.pack_into("<H", b, o, v)
def p32(b, o, v): struct.pack_into("<I", b, o, v)
def p64(b, o, v): struct.pack_into("<Q", b, o, v)

def load_image(path, section, relocations):
    parsed = parse_elf(path)
    sec = parsed["section_by_name"][section]
    image = bytearray(parsed["data"][sec["offset"]:sec["offset"] + sec["size"]])
    for rel in parsed["relocations"]:
        if rel["target_index"] != sec["index"]: continue
        kind, value = relocations[rel["symbol"]]
        off = rel["offset"]
        if kind == "map":
            image[off + 1] = (image[off + 1] & 0x0f) | 0x10
            struct.pack_into("<i", image, off + 4, 0)
            struct.pack_into("<i", image, off + 12, 0)
        else:
            image[off + 1] = (image[off + 1] & 0x0f) | 0x20
            struct.pack_into("<i", image, off + 4, value)
    return hashlib.sha256(image).digest(), len(image) // 8

def policy():
    b = bytearray(256); b[:8] = b"EBPFPOL1"; p16(b,8,1); p16(b,10,256); p32(b,12,256)
    p32(b,16,2); p32(b,20,(1<<2)|(1<<3)); b[24:40]=REALM; p64(b,40,1)
    b[80:112]=h("component-call-host-policy"); p64(b,112,(1<<2)|(1<<3))
    p64(b,120,1<<63); p64(b,128,1<<63); p32(b,136,1000000); p32(b,140,1000000)
    p32(b,144,512); p32(b,148,7800); p32(b,152,1); p64(b,160,10304)
    p64(b,168,7800); b[176:208]=KERNEL_ABI
    return bytes(b)

def resource(value_size):
    b=bytearray(96); p32(b,0,1); p32(b,4,7); p32(b,8,2); p32(b,12,4)
    p32(b,16,value_size); p32(b,20,1); p64(b,40,4+value_size)
    p64(b,48,(value_size+7)&~7); return bytes(b)

def descriptor(name, pol_digest, image_digest, insns, *, domain, use, provider_type,
               abi, context, schema, initial, value_size=0, component_id=None,
               capability=0, effect=0, contract=None, interface=None, elf_digest=None,
               predecessor_content=None, predecessor_policy=None, component_version=1):
    b=bytearray(1024); b[:8]=b"EBPFDES1"; p16(b,8,1); p16(b,10,1024); p32(b,12,1024)
    p32(b,16,1); p32(b,20,domain); p32(b,24,use); p32(b,28,1); p32(b,32,2 if domain==2 else 3)
    b[40:56]=REALM; p64(b,56,1); b[64:96]=pol_digest; b[96:128]=h("component-call-host-policy")
    b[128:144]=component_id or h(name)[:16]; p64(b,144,component_version); p64(b,152,provider_type); p64(b,160,1)
    p64(b,168,1); b[176:208]=predecessor_policy or h("predecessor-policy")
    b[208:240]=predecessor_content or h("predecessor-content")
    b[240:272]=contract or h("component-call-contract"); b[272:304]=interface or h("component-call-prototype")
    b[304:336]=h("component-call-authority"); b[336:368]=h(name+"-abstract")
    b[368:400]=h(name+"-concrete"); b[400:432]=elf_digest; b[432:464]=image_digest
    b[464:496]=initial; p64(b,496,abi); p32(b,504,1); p32(b,508,context); p64(b,512,schema)
    p64(b,520,capability); p64(b,528,effect); p32(b,536,31); p32(b,540,0x210 if domain==2 else 0x410)
    p32(b,544,insns); p32(b,548,1000000); p32(b,552,512); p32(b,556,context); p64(b,568,context)
    if value_size: p32(b,564,1); b[576:672]=resource(value_size)
    return bytes(b)

def main():
    global OBJECT
    ap=argparse.ArgumentParser(); ap.add_argument("--objects",type=pathlib.Path,required=True)
    ap.add_argument("--output",type=pathlib.Path,required=True); ap.add_argument("--call-btf-id",type=int,required=True)
    ap.add_argument("--publish-btf-id",type=int,required=True)
    ap.add_argument("--object-id",type=lambda value:int(value,0),default=OBJECT)
    a=ap.parse_args(); a.output.mkdir(); OBJECT=a.object_id
    pol=policy(); pd=hashlib.sha256(b"eBPFOS-policy-v1\0"+pol).digest(); (a.output/"policy.bin").write_bytes(pol)
    prov_img,prov_n=load_image(a.objects/"provider.bpf.o","syscall/ebpfos_component_call",
        {"component_state":("map",0)})
    noop_img,noop_n=load_image(a.objects/"provider-noop.bpf.o","syscall/ebpfos_component_call",{})
    call_img,call_n=load_image(a.objects/"caller.bpf.o","syscall/ebpfos_component_import_call",
        {"ebpfos_executor_import_manifest":("map",0),"bpf_ebpfos_executor_root_call":("kfunc",a.call_btf_id)})
    bad_img,bad_n=load_image(a.objects/"caller-invalid.bpf.o","syscall/ebpfos_component_import_call",
        {"ebpfos_executor_import_manifest":("map",0),"bpf_ebpfos_executor_root_call":("kfunc",a.call_btf_id)})
    pub_img,pub_n=load_image(a.objects/"publisher.bpf.o","syscall/ebpfos_executor_root_publish",
        {"ebpfos_executor_root_manifest":("map",0),
         "bpf_ebpfos_executor_root_publish":("kfunc",a.publish_btf_id)})
    contract=h("component-call-contract"); proto=h("component-call-prototype")
    state=struct.pack("<Q",7)
    provider=descriptor("provider",pd,prov_img,prov_n,domain=3,use=12,provider_type=PROVIDER_TYPE,
        abi=CALL_ABI,context=304,schema=SCHEMA,initial=hashlib.sha256(state).digest(),value_size=8,
        contract=contract,interface=proto,
        elf_digest=hashlib.sha256((a.objects/"provider.bpf.o").read_bytes()).digest())
    provider_content=hashlib.sha256(b"eBPFOS-content-v1\0"+provider).digest()
    provider_v2=descriptor("provider",pd,prov_img,prov_n,domain=3,use=12,provider_type=PROVIDER_TYPE,
        abi=CALL_ABI,context=304,schema=SCHEMA,initial=hashlib.sha256(state).digest(),value_size=8,
        contract=contract,interface=proto,component_id=h("provider")[:16],component_version=2,
        predecessor_policy=pd,predecessor_content=provider_content,
        elf_digest=hashlib.sha256((a.objects/"provider.bpf.o").read_bytes()).digest())
    provider_v2_content=hashlib.sha256(b"eBPFOS-content-v1\0"+provider_v2).digest()
    provider_v3=descriptor("provider",pd,prov_img,prov_n,domain=3,use=12,provider_type=PROVIDER_TYPE,
        abi=CALL_ABI,context=304,schema=SCHEMA,initial=hashlib.sha256(state).digest(),value_size=8,
        contract=contract,interface=proto,component_id=h("provider")[:16],component_version=3,
        predecessor_policy=pd,predecessor_content=provider_v2_content,
        elf_digest=hashlib.sha256((a.objects/"provider.bpf.o").read_bytes()).digest())
    provider_v3_content=hashlib.sha256(b"eBPFOS-content-v1\0"+provider_v3).digest()
    # A provider that is admitted, sealed, published and entered, and produces
    # no effect. Same contract and prototype digests as the real one, so it is
    # a legitimate binding for the role: only its behaviour differs.
    noop=descriptor("provider-noop",pd,noop_img,noop_n,domain=3,use=12,provider_type=PROVIDER_TYPE,
        abi=CALL_ABI,context=304,schema=SCHEMA,initial=EMPTY,contract=contract,interface=proto,
        component_id=h("provider")[:16],
        elf_digest=hashlib.sha256((a.objects/"provider-noop.bpf.o").read_bytes()).digest())
    noop_content=hashlib.sha256(b"eBPFOS-content-v1\0"+noop).digest()
    def import_manifest(role):
        imp=bytearray(10304); p32(imp,0,1); p32(imp,4,1); imp[32:64]=h("component-call-provenance")
        o=64; p64(imp,o,OBJECT); p64(imp,o+8,role); p64(imp,o+16,PROVIDER_TYPE); p64(imp,o+24,SCHEMA)
        p64(imp,o+48,CALL_ABI); p32(imp,o+56,304); p32(imp,o+64,7); p32(imp,o+68,8)
        p32(imp,o+72,8); p64(imp,o+80,7); p64(imp,o+88,0xffffffffffffffff)
        imp[o+96:o+128]=contract; imp[o+128:o+160]=proto
        return imp
    imp=import_manifest(ROLE); bad_imp=import_manifest(ROLE ^ 1)
    caller=descriptor("caller",pd,call_img,call_n,domain=2,use=11,provider_type=0x43414c4c45520001,
        abi=IMPORT_ABI,context=304,schema=IMPORT_SCHEMA,initial=hashlib.sha256(imp).digest(),value_size=len(imp),
        elf_digest=hashlib.sha256((a.objects/"caller.bpf.o").read_bytes()).digest())
    invalid=descriptor("caller-invalid",pd,bad_img,bad_n,domain=2,use=11,provider_type=0x43414c4c45520002,
        abi=IMPORT_ABI,context=304,schema=IMPORT_SCHEMA,initial=hashlib.sha256(bad_imp).digest(),value_size=len(bad_imp),
        elf_digest=hashlib.sha256((a.objects/"caller-invalid.bpf.o").read_bytes()).digest())
    def root_manifest(content):
        b=bytearray(6200); p32(b,0,1); p32(b,4,1); p64(b,8,OBJECT)
        p64(b,24,ROLE); p64(b,32,PROVIDER_TYPE); p64(b,40,SCHEMA)
        b[56:88]=content; b[88:120]=contract; b[6168:6200]=h("component-call-platform")
        return b
    root=root_manifest(provider_content); noop_root=root_manifest(noop_content)
    root_v2=root_manifest(provider_v2_content); root_v3=root_manifest(provider_v3_content)
    root_id=bytes.fromhex("01000000544f4f520000000000000000")
    publisher=descriptor("publisher",pd,pub_img,pub_n,domain=2,use=10,provider_type=PUBLISHER_TYPE,
        abi=ROOT_ABI,context=56,schema=ROOT_SCHEMA,initial=hashlib.sha256(root).digest(),value_size=len(root),
        component_id=root_id,capability=1<<63,effect=1<<63,
        elf_digest=hashlib.sha256((a.objects/"publisher.bpf.o").read_bytes()).digest())
    noop_publisher=descriptor("publisher",pd,pub_img,pub_n,domain=2,use=10,provider_type=PUBLISHER_TYPE,
        abi=ROOT_ABI,context=56,schema=ROOT_SCHEMA,initial=hashlib.sha256(noop_root).digest(),
        value_size=len(noop_root),component_id=root_id,capability=1<<63,effect=1<<63,
        elf_digest=hashlib.sha256((a.objects/"publisher.bpf.o").read_bytes()).digest())
    def publisher_for(root_value):
        return descriptor("publisher",pd,pub_img,pub_n,domain=2,use=10,provider_type=PUBLISHER_TYPE,
            abi=ROOT_ABI,context=56,schema=ROOT_SCHEMA,initial=hashlib.sha256(root_value).digest(),
            value_size=len(root_value),component_id=root_id,capability=1<<63,effect=1<<63,
            elf_digest=hashlib.sha256((a.objects/"publisher.bpf.o").read_bytes()).digest())
    for name,value in (("provider",provider),("caller",caller),("caller-invalid",invalid),
                       ("publisher",publisher),("provider-noop",noop),
                       ("publisher-noop",noop_publisher),
                       ("provider-v2",provider_v2),("provider-v3",provider_v3),
                       ("publisher-v2",publisher_for(root_v2)),
                       ("publisher-v3",publisher_for(root_v3))):
        (a.output/(name+".descriptor.bin")).write_bytes(value)
    (a.output/"caller.manifest.bin").write_bytes(imp)
    (a.output/"caller-invalid.manifest.bin").write_bytes(bad_imp)
    (a.output/"publisher.manifest.bin").write_bytes(root)
    (a.output/"publisher-noop.manifest.bin").write_bytes(noop_root)
    (a.output/"publisher-v2.manifest.bin").write_bytes(root_v2)
    (a.output/"publisher-v3.manifest.bin").write_bytes(root_v3)
    (a.output/"provider-v2.manifest.bin").write_bytes(state)
    (a.output/"provider-v3.manifest.bin").write_bytes(state)
    (a.output/"provider.manifest.bin").write_bytes(state)
    print("COMPONENT_CALL_PACKAGE_PASS provider_insns=%d caller_insns=%d publisher_insns=%d "
          "noop_provider_insns=%d"%(prov_n,call_n,pub_n,noop_n))
if __name__ == "__main__": main()
