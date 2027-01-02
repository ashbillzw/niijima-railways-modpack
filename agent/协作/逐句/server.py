from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit,parse_qs
import json,os,socket
import writer as w
port=int(os.environ.get("ZHUJU_PORT","18771"))
host="127.0.0.1:"+str(port)
class LocalServer(ThreadingHTTPServer):
    # Never let two versions of the writer share one editor URL.
    allow_reuse_port=False
    allow_reuse_address=os.name!="nt"
    def server_bind(self):
        if os.name=="nt":
            self.socket.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
        super().server_bind()

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def send(self,data,code=200,mime="application/json"):
        if not isinstance(data,bytes):
            data=json.dumps(data,ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Type",mime+"; charset=utf-8")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Content-Security-Policy","default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.send_header("Content-Length",str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    def do_GET(self):
        if self.headers.get("Host")!=host:return self.send({},403)
        u=urlsplit(self.path)
        if u.path in ("/","/style.css","/app.js"):
            name=u.path[1:] or "index.html"
            return self.send((w.HERE/name).read_bytes(),200,{"index.html":"text/html","style.css":"text/css","app.js":"text/javascript"}[name])
        try:
            if u.path=="/docs":return self.send(w.listing())
            if u.path=="/state":
                query=parse_qs(u.query)
                s=w.read(query.get("doc",["c17"])[0])
                return self.send(None if str(s["rev"])==query.get("rev",[""])[0] else w.view(s))
        except (FileNotFoundError,ValueError):pass
        self.send({},404)
    def do_POST(self):
        if (self.headers.get("Host")!=host or self.headers.get("Origin")!="http://"+host
            or self.headers.get_content_type()!="application/json" or self.path!="/action"):
            return self.send({},403)
        try:
            size=int(self.headers.get("Content-Length","0"))
            if size>600000 or size<1:return self.send({},413)
            q=json.loads(self.rfile.read(size))
            if q["op"]=="new":
                s=w.create(w.uid())
            else:
                s=w.update(q["id"],q)
            return self.send(w.view(s))
        except w.Conflict:return self.send(w.view(w.read(q["id"])),409)
        except (TypeError,KeyError,FileNotFoundError,ValueError):return self.send({},400)
if __name__=="__main__":
    with LocalServer(("127.0.0.1",port),Handler) as server:
        w.init()
        print("http://"+host+"/?doc=c17",flush=True)
        server.serve_forever()
