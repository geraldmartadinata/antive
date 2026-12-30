"""Fail-closed namespace proof, no OCR/Data access before this guard."""
import json
import os
from pathlib import Path
import sys

interfaces=sorted(l.split(":",1)[0].strip() for l in Path("/proc/net/dev").read_text().splitlines()[2:] if ":" in l)
ipv4=Path("/proc/net/route").read_text().splitlines()[1:]
ipv6=[x.split() for x in Path("/proc/net/ipv6_route").read_text().splitlines() if x.strip()]
# Linux may expose two all-zero IPv6 RTF_REJECT|RTF_NONEXTHOP placeholders
# on loopback in an otherwise empty namespace. Reject any usable route.
reject=[x for x in ipv6 if len(x)==10 and x[-1]=="lo" and int(x[8],16)&0x0200
        and x[0]=="0"*32 and x[1]=="00" and x[4]=="0"*32]
sockets=[]
for fd in Path("/proc/self/fd").iterdir():
    try:
        if os.readlink(fd).startswith("socket:"):
            sockets.append(fd.name)
    except FileNotFoundError:
        pass  # procfs directory iterator fd closed before reading its link
assert interfaces==["lo"] and not ipv4 and len(reject)==len(ipv6) and not sockets
assert os.environ.get("ORT_DISABLE_TELEMETRY")=="1"
available=sorted(os.sched_getaffinity(0))
requested=sorted(set(map(int,os.environ.get("ANTIVE_TELEMETRY_CPUS","7,8").split(","))))
assert requested and len(requested)<=2 and set(requested)<=set(available)
os.sched_setaffinity(0,requested)
assert sorted(os.sched_getaffinity(0))==requested
print(json.dumps({"event":"offline_namespace_proof","interfaces":interfaces,
    "ipv4_routes":len(ipv4),"ipv6_usable_routes":len(ipv6)-len(reject),
    "ipv6_kernel_reject_placeholders":len(reject),"inherited_socket_fds":len(sockets),
    "ORT_DISABLE_TELEMETRY_before_python":"1","cpu_affinity":requested,"thread_caps":
    {k:os.environ.get(k) for k in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS")}}),flush=True)
os.execve(sys.executable,[sys.executable,"-B",*sys.argv[1:]],os.environ)
