"""Private loopback controls for one project. No upload endpoint or remote files."""
import json,os,re,subprocess,sys,threading,secrets,webbrowser,shutil,mimetypes
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
import motion,fixture
from motion import RUNS,ROOT
nonce=secrets.token_hex(24)
mutex=threading.Lock()
cases=set()
reviews={}
def make(src):
    case=motion.create(src)
    cases.add(case.name)
    return case.name
class Session(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def send(self,body,status=200,kind='application/json'):
        self.send_response(status);self.send_header('Content-Type',kind);self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('X-Frame-Options','DENY')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers();self.wfile.write(body)
    def route(self):
        path=urlsplit(self.path).path.strip('/').split('/')
        if self.headers.get('Host')!=address or len(path)<3 or path[0]!=nonce or path[1] not in cases:raise ValueError()
        return path[1],'/'.join(path[2:])
    def do_GET(self):
        try:
            name,leaf=self.route()
            if name in reviews.values():
                if not re.fullmatch(r'index\.html|trace\.json|(?:source|render)-[0-9]+\.png',leaf):raise ValueError()
            elif not re.fullmatch(r'index\.html|flag-[0-9]+\.jpg|before\.webm|feed\.js|events\.jsonl|data\.json|(?:both|steady|smooth|handheld|transfer|conform)-[a-z0-9_-]{8}/(?:motion\.(?:mp4|mov)|after\.webm|map\.csv)',leaf):raise ValueError()
            f=RUNS/name/leaf
            if not f.resolve().is_relative_to(RUNS/name) or not f.is_file():raise ValueError()
        except ValueError:return self.send(b'{}',404)
        kind=mimetypes.guess_type(leaf)[0] or 'application/octet-stream'
        if f.suffix not in ('.webm','.mp4','.mov'):return self.send(f.read_bytes(),kind=kind)
        size=f.stat().st_size;start=0;end=size-1
        rg=re.fullmatch(r'bytes=(\d+)-(\d*)',self.headers.get('Range',''))
        if rg:
            start=int(rg[1]);end=min(end,int(rg[2] or end))
            if start>end:return self.send(b'',416)
        self.send_response(206 if rg else 200)
        self.send_header('Content-Type',kind);self.send_header('Accept-Ranges','bytes')
        if rg:self.send_header('Content-Range',f'bytes {start}-{end}/{size}')
        left=end-start+1;self.send_header('Content-Length',str(left));self.end_headers()
        with f.open('rb') as h:
            h.seek(start)
            try:
                while left:
                    chunk=h.read(min(left,1048576))
                    if not chunk:break
                    self.wfile.write(chunk);left-=len(chunk)
            except (BrokenPipeError,ConnectionResetError):pass
    def do_POST(self):
        try:name,action=self.route()
        except ValueError:return self.send(b'{}',404)
        if self.headers.get('Origin')!='http://'+address or self.headers.get('X-Motion')!='local':return self.send(b'{}',403)
        if not mutex.acquire(False):return self.send(b'{"error":"Busy"}',409)
        try:
            if name in reviews.values():raise ValueError('Read-only review')
            if re.fullmatch(r'native/(?:both|smooth)-[a-z0-9_-]{8}',action):
                from native_review import build as native_build
                version=action.split('/')[1]
                key=(name,version)
                if key not in reviews:
                    folder=native_build(name,version)
                    reviews[key]=folder.name
                    cases.add(folder.name)
                result=dict(new=reviews[key])
            elif action=='lab':
                from lab import build
                new,_,_=build()
                cases.add(new)
                result=dict(new=new)
            elif action=='demo':
                src=RUNS/'fixture'/'Pan.mp4'
                if not src.is_file():fixture.build(src.parent)
                result=dict(new=make(src))
            elif action in ('open','attach'):
                selected=subprocess.run(['zenity','--file-selection','--title=Choose an SDR video'],capture_output=True,text=True)
                if selected.returncode:raise ValueError('Selection canceled or desktop unavailable')
                new=make(Path(selected.stdout.rstrip('\n')))
                result=dict(new=new) if action=='open' else motion.run(name,['reference',new])
            elif re.fullmatch(r'render/(smooth|steady|both|handheld|transfer|conform)/(flow|rife)(/[a-z0-9_.-]{1,24}){0,6}',action):
                result=motion.run(name,action.split('/'))
            else:raise ValueError('Unknown action')
            self.send(json.dumps(result).encode())
        except Exception as e:self.send(json.dumps(dict(error=str(e))).encode(),400)
        finally:mutex.release()
if __name__=='__main__':
    RUNS.mkdir(exist_ok=True)
    if len(sys.argv)>1 and re.fullmatch('pm-[a-z0-9_-]{8}',sys.argv[1]):
        name=sys.argv[1]
        if not (RUNS/name/'index.html').is_file():raise ValueError('Case missing')
        cases.add(name)
    elif len(sys.argv)>1:name=make(Path(sys.argv[1]))
    else:
        src=RUNS/'fixture'/'Pan.mp4'
        if not src.is_file():fixture.build(src.parent)
        name=make(src)
    server=ThreadingHTTPServer(('127.0.0.1',0),Session)
    address=f'127.0.0.1:{server.server_port}'
    url=f'http://{address}/{nonce}/{name}/index.html'
    print(url,flush=True)
    if not os.environ.get('HEADLESS'):webbrowser.open(url)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
