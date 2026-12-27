"""Local single-user video editor. Run with python -X utf8 studio.py."""
from flask import Flask,request,jsonify,send_file,send_from_directory,abort
from werkzeug.serving import make_server
from werkzeug.exceptions import HTTPException
import sys,threading,uuid,logging,webbrowser,os,io,json,re,time,traceback,shutil
from pathlib import Path
from planner import ROOT,verbatim,write
from render import STYLES,media,folder,build,preview,audio,sf
os.chdir(ROOT)
DB=ROOT/'projects'
DB.mkdir(exist_ok=True)
PORT=18736
URL=f'http://127.0.0.1:{PORT}'
app=Flask(__name__,static_folder=None)
app.config['MAX_CONTENT_LENGTH']=1024*1024*1024
logging.basicConfig(filename=ROOT/'运行日志.txt',encoding='utf8',level=logging.WARNING)
logging.getLogger('werkzeug').setLevel(logging.ERROR)
lock=threading.RLock()
thumbs=threading.Semaphore(2)
job={}
stop=threading.Event()
server=None
@app.before_request
def secure():
    if request.host!=f'127.0.0.1:{PORT}' or (request.method=='POST' and (request.headers.get('X-Workbench')!='1' or request.headers.get('Origin',URL)!=URL)):abort(403)
@app.after_request
def headers(resp):
    resp.headers['X-Content-Type-Options']='nosniff'
    resp.headers['Content-Security-Policy']="default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' blob: data:; media-src 'self' blob:; frame-ancestors 'none'; object-src 'none'; base-uri 'none'"
    resp.headers['Cache-Control']='no-store'
    return resp
@app.errorhandler(Exception)
def problem(e):
    if isinstance(e,HTTPException):return jsonify(error='上传超过 1 GB' if e.code==413 else e.description),e.code
    if not isinstance(e,ValueError):logging.exception('Request failed')
    return jsonify(error=str(e)),400
def getid(k):
    if not re.fullmatch(r'demo|[a-f0-9]{12}',str(k)):abort(404)
    return DB/k
def read(k):
    path=getid(k)/'project.json'
    if not path.exists():raise ValueError('项目不存在')
    return json.loads(path.read_text(encoding='utf8'))
def save(p):
    path=getid(p['id']);path.mkdir(exist_ok=True)
    p['updated']=time.time()
    tmp=path/'_next.json'
    tmp.write_text(json.dumps(p,ensure_ascii=False,indent=2),encoding='utf8')
    tmp.replace(path/'project.json')
def check(p):
    p['title']=p['title'].strip()
    if not 1<=len(p['title'])<=50:raise ValueError('片名需要 1 到 50 个字')
    if p['ratio'] not in ['16:9','9:16'] or p['quality'] not in (720,1080) or p['voice'] not in [45,46,47,48,49,50,51,52] or not .7<=p['speed']<=1.35 or p['accent'] not in ('mint','gold','white') or not 0<=p['volume']<=80:raise ValueError('请检查声音和画面设置')
    if len(p['notes'])>50000:raise ValueError('资料最多 5 万字')
    if len(p['shots'])>300:raise ValueError('每个项目上限 300 镜')
    media(p,p['music'])
    for s in p['shots']:
        if s['style'] not in STYLES or len(s['heading'])>22 or len(s['text'])>700:raise ValueError('请检查分镜，标题最多 22 字，单镜旁白最多 700 字')
        media(p,s['asset'])
def change(k,body):
    p=read(k)
    if body['rev']!=p['rev']:raise ValueError('此项目在另一个窗口有更新，请刷新页面')
    for key in ('title','shots','music','volume','notes','ratio','quality','voice','speed','accent','subs','titles','tone','count','search'):
        p[key]=body[key]
    check(p)
    if p!=read(k):p['rev']+=1;save(p)
    return p
@app.get('/')
def ui():return send_file(ROOT/'ui/index.html')
@app.get('/ui/<name>')
def resource(name):return send_from_directory(ROOT/'ui',name)
@app.get('/api/state')
def state():
    a=[]
    with lock:
        for path in DB.glob('*/project.json'):
            try:
                p=read(path.parent.name)
                a.append(dict(id=p['id'],title=p['title'],updated=p['updated'],count=len(p['shots']),ready=p.get('result',{}).get('rev')==p['rev']))
            except Exception:logging.exception('Failed to read project')
        return jsonify(name='frame-local-01',styles=STYLES,projects=sorted(a,key=lambda z:-z['updated']),job=job)
@app.get('/api/project/<k>')
def load(k):return jsonify(read(k))
@app.post('/api/save/<k>')
def edit(k):
    with lock:
        if job.get('running') and job['id']==k:raise ValueError('当前项目正在制作')
        return jsonify(change(k,request.get_json()))
@app.get('/preview/<k>/<int:i>')
def image(k,i):
    p=read(k);f=io.BytesIO()
    with thumbs:preview(p,i,False,'small' in request.args).save(f,'JPEG',quality=91)
    f.seek(0);return send_file(f,mimetype='image/jpeg')
@app.get('/out/<k>/<ver>/<name>')
def file(k,ver,name):
    if not re.fullmatch(r'\d{8}-\d{6}-[a-f0-9]{4}',ver):abort(404)
    return send_from_directory(getid(k)/'exports'/ver,name,conditional=True,as_attachment='download' in request.args)
@app.get('/listen/<k>')
def listen(k):return send_file(getid(k)/'listen.wav',mimetype='audio/wav')
@app.post('/api/file/<k>')
def upload(k):
    path=getid(k)/'assets';path.mkdir(exist_ok=True)
    f=request.files['file'];ext=Path(f.filename).suffix.lower()
    if ext not in (('.mp3','.wav','.flac','.m4a') if 'music' in request.args else ('.mp4','.mov','.m4v','.webm','.jpg','.jpeg','.png','.webp')):raise ValueError('不支持这种素材格式')
    name=uuid.uuid4().hex[:16]+ext
    f.save(path/name)
    if 'music' not in request.args:
        try:
            from visual import still
            still(path/name,'aurora',160,90,0)
        except Exception:
            (path/name).unlink(missing_ok=True)
            raise ValueError('素材无法解码，请换用有效的图片或视频')
    return jsonify(asset=name)
@app.post('/api/text')
def importtext():
    f=request.files['file'];ext=Path(f.filename).suffix.lower()
    data=f.read(30*1024*1024+1)
    if len(data)>30*1024*1024:raise ValueError('文档请控制在 30 MB 内')
    if ext=='.docx':
        import docx
        txt='\n'.join(t.text for t in docx.Document(io.BytesIO(data)).paragraphs)
    elif ext=='.pdf':
        import fitz
        with fitz.open(stream=data,filetype='pdf') as d:txt='\n'.join(page.get_text() for page in d)
    elif ext in ['.txt','.md']:
        try:txt=data.decode('utf-8-sig')
        except UnicodeError:txt=data.decode('gb18030')
    else:raise ValueError('请选择 txt、md、docx 或文字版 PDF')
    if not txt.strip():raise ValueError('没有提取到文字，扫描件请先转成文字')
    return jsonify(text=txt)
@app.post('/api/open/<k>')
def openfolder(k):
    p=read(k);directory=getid(k)
    if p.get('result') and 'project' not in request.args:directory=directory/'exports'/p['result']['version']
    os.startfile(directory)
    return jsonify(ok=True)
def start(p,mode,index=0):
    global job
    if job.get('running'):raise ValueError('请等待当前任务结束')
    stop.clear()
    job=dict(id=p['id'],mode=mode,running=True,progress=1,stage='准备项目',started=time.time())
    def update(n,s):
        if stop.is_set():raise InterruptedError('任务已取消')
        job.update(progress=n,stage=s)
    def worker():
        try:
            if mode in ('auto','plan'):
                p['shots']=write(p,update)
                update(33,'已生成分镜')
                check(p);p['rev']+=1;save(p)
            if mode=='listen':
                say=lambda:update(50,'正在合成这一镜的旁白')
                say();data,_,_=audio(p,index,say)
                sf.write(folder(p)/'listen.wav',data,24000)
            if mode in ('auto','render'):
                if not p['shots'] or any(not s['text'].strip() for s in p['shots']):raise ValueError('请为每一镜写好旁白')
                if not shutil.which('ffmpeg') or not shutil.which('ffprobe'):raise ValueError('找不到 FFmpeg 或 FFprobe，请检查系统环境')
                p['result']=build(p,update);save(p)
            job.update(progress=100,stage='制作完成')
        except Exception as e:
            if not isinstance(e,InterruptedError):logging.exception('Job failed')
            job.update(error=str(e) or type(e).__name__,stage='任务已停止')
        finally:job.update(running=False)
    threading.Thread(target=worker,daemon=True).start()
    return jsonify(job)
@app.post('/api/new')
def new():
    with lock:
        if job.get('running'):raise ValueError('请等待当前任务结束')
        b=request.get_json();k=uuid.uuid4().hex[:12]
        p=dict(id=k,title=b['title'],rev=1,shots=[],notes=b.get('notes',''),tone=b['tone'],count=int(b['count']),ratio=b['ratio'],quality=b.get('quality',720),voice=b.get('voice',49),speed=1.,accent='mint',subs=True,titles=True,music='',volume=12,search=bool(b['search']),refs=[],notice='')
        if p['count'] not in [3,5,8,12,18]:raise ValueError('镜头数无效')
        mode='auto' if b['auto'] else 'plan'
        if b.get('original'):
            p['shots']=verbatim(b['script']);p['notice']='按原稿分镜，未联网检索。'
            if not p['shots']:raise ValueError('请先填写原稿')
            mode='render' if b['auto'] else 'import'
        check(p);save(p);return start(p,mode)
@app.post('/api/run/<k>/<mode>')
def launch(k,mode):
    with lock:
        if mode not in ['listen','render','plan','auto']:abort(400)
        p=read(k)
        if mode in ('plan','auto') and p['shots']:raise ValueError('请新建项目写稿，避免覆盖当前修改。')
        return start(p,mode,int(request.args.get('i','0')))
@app.get('/api/job')
def progress():return jsonify(job)
@app.post('/api/cancel')
def cancel():stop.set();return jsonify(ok=True)
@app.post('/api/quit')
def quitapp():
    if job.get('running'):raise ValueError('有任务正在执行，请先停止任务')
    threading.Thread(target=server.shutdown,daemon=True).start()
    return jsonify(ok=True)
if __name__=='__main__':
    try:
        import requests
        sess=requests.Session();sess.trust_env=False
        try:active=sess.get(URL+'/api/state',timeout=1).json().get('name')=='frame-local-01'
        except Exception:active=False
        if not active:server=make_server('127.0.0.1',PORT,app,threaded=True)
        if '--no-browser' not in sys.argv:webbrowser.open(URL)
        if server:server.serve_forever()
    except Exception:logging.exception('Start failed');raise
