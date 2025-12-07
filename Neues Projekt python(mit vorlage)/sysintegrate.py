import socket,os,platform,subprocess,time,json,asyncio
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from threading import Thread

STATE={"hosts":[],"ports":{},"http":{}}

def getip():
    try:
        s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
        s.connect(("8.8.8.8",80))
        ip=s.getsockname()[0];s.close();return ip
    except: return socket.gethostbyname(socket.gethostname())

def ping(h):
    if platform.system().lower().startswith("win"):
        cmd=["ping","-n","1",h]
    else: cmd=["ping","-c","1",h]
    return subprocess.run(cmd,stdout=subprocess.DEVNULL).returncode==0

def portopen(h,p):
    try:
        socket.create_connection((h,p),timeout=0.5).close();return True
    except: return False

def httpcheck(h):
    import urllib.request
    for u in [f"http://{h}",f"https://{h}"]:
        try:
            st=time.perf_counter()
            r=urllib.request.urlopen(u,timeout=1)
            return r.getcode(),round((time.perf_counter()-st)*1000,1)
        except: pass
    return None,None

async def scan():
    ip=getip()
    net=".".join(ip.split(".")[:3])+"."
    hosts=[net+str(i) for i in range(1,255)]
    loop=asyncio.get_event_loop()
    tasks=[loop.run_in_executor(None,ping,h) for h in hosts]
    res=await asyncio.gather(*tasks)
    STATE["hosts"]=[h for h,r in zip(hosts,res) if r]
    for h in STATE["hosts"]:
        STATE["ports"][h]={}
        for p in [22,80,443,445,3389]:
            STATE["ports"][h][p]=portopen(h,p)
        st,lat=httpcheck(h)
        STATE["http"][h]={"status":st,"latency":lat}

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path=="/":
            self.send_response(200);self.send_header("Content-Type","text/html");self.end_headers()
            self.wfile.write(b"<h1>Dashboard</h1><a href='/api'>API</a>")
        elif self.path=="/api":
            self.send_response(200);self.send_header("Content-Type","application/json");self.end_headers()
            self.wfile.write(json.dumps(STATE).encode())
    def do_POST(self):
        if self.path=="/scan":
            asyncio.run(scan())
            self.send_response(200);self.end_headers();self.wfile.write(b"ok")

def serve():
    ThreadingHTTPServer(("127.0.0.1",8080),H).serve_forever()

def cli():
    while True:
        c=input("> ")
        if c=="scan": asyncio.run(scan());print("fertig")
        elif c=="serve": Thread(target=serve,daemon=True).start();print("http://127.0.0.1:8080")
        elif c in ("exit","quit"):break

if __name__=="__main__":cli()

