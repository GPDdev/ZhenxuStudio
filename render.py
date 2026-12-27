import shutil,time,hashlib,subprocess,json,math,os,re,uuid
from functools import lru_cache
import soundfile as sf
import numpy as np, cv2
from visual import still,composite,plate,caption,STYLES
from planner import ROOT,chunks
FPS=24
SR=24000
def folder(p):return ROOT/'projects'/p['id']
def media(p,key):
    if not key:return None
    if not re.fullmatch(r'[0-9a-f]{16}\.(jpg|jpeg|png|webp|mp4|mov|webm|m4v|wav|mp3|m4a|flac)',key):raise ValueError('素材名称无效')
    path=folder(p)/'assets'/key
    if not path.is_file():raise ValueError('缺少已导入的素材，请重新选择')
    return path
def size(p,scale=1):
    v=int(p['quality']*scale);u=int(v*16/9)
    return (u,v) if p['ratio']=='16:9' else (v,u)
def preview(p,i,cover=False,small=False):
    shot=p['shots'][i]
    w,h=size(dict(p,quality=360 if small else 720))
    base=still(media(p,shot['asset']),shot['style'],w,h,i)
    return composite(base,p,i,cover)
@lru_cache(1)
def speaker():
    import sherpa_onnx as tts
    base=ROOT/'runtime'/'voice'
    k=tts.OfflineTtsKokoroModelConfig(model=str(base/'model.onnx'),voices=str(base/'voices.bin'),tokens=str(base/'tokens.txt'),lexicon=str(base/'lexicon-zh.txt'),lang='zh')
    return tts.OfflineTts(tts.OfflineTtsConfig(model=tts.OfflineTtsModelConfig(kokoro=k,num_threads=4,debug=False)))
def speakable(s):
    digits='零一二三四五六七八九'
    def number(m):
        z=m.group()
        if len(z)>4 or z.startswith('0') or s[m.end():m.end()+1]=='年':return ''.join(digits[int(x)] for x in z)
        text=''
        for j,c in enumerate(z):
            unit=len(z)-1-j
            if c!='0':text+=('' if j==0 and c=='1' and unit==1 else digits[int(c)])+['','十','百','千'][unit]
            elif text and text[-1]!='零':text+='零'
        return text.rstrip('零')
    s=re.sub(r'(\d+(?:\.\d+)?)%',r'百分之\1',s)
    s=re.sub(r'(?<=\d)\.([0-9]+)',lambda m:'点'+''.join(digits[int(c)] for c in m[1]),s)
    s=re.sub('[0-9]+',number,s)
    for a,b in [('BBS','比比诶丝'),('AI','诶爱'),('CPU','西皮优'),('GPU','基皮优'),('WiFi','无线网'),('QQ','扣扣'),('APP','应用'),('°C','摄氏度'),('℃','摄氏度')]:s=s.replace(a,b)
    return re.sub('[“”《》\\s]','',s).replace('、','，')
def lines(text):
    seq=[]
    for piece in re.findall(r'.+?(?:[。？！；!?，：,;]+[”」]?|$)',text.strip(),re.S):
        for v in chunks(piece,26):
            if seq and len(seq[-1])+len(v)<=24 and (len(seq[-1])<8 or len(v)<=5 or seq[-1][-1] not in '。？！?!'):seq[-1]+=v
            else:seq.append(v)
    return seq
def audio(p,i,update):
    shot=p['shots'][i];out=[];marks=[];at=0
    cache=folder(p)/'cache';cache.mkdir(exist_ok=True)
    for line in lines(shot['text']):
        update()
        txt=speakable(line)
        if not re.search('[a-zA-Z\u3400-\u9fff]',txt):continue
        name=hashlib.sha256(f"v2.{p['voice']}.{p['speed']}.{txt}".encode()).hexdigest()[:20]+'.wav'
        path=cache/name
        if not path.exists():
            r=speaker().generate(txt,sid=p['voice'],speed=p['speed'])
            y=np.asarray(r.samples,dtype='float32')
            if not len(y) or np.amax(abs(y))<.001:raise ValueError('第 %d 镜无法读出，请检查旁白，建议改为中文。'%(i+1))
            peak=np.amax(abs(y));ids=np.flatnonzero(abs(y)>peak*.009)
            y=y[max(0,ids[0]-1000):ids[-1]+1900]*.87/max(.05,peak)
            sf.write(path,y,SR)
        y,_=sf.read(path,dtype='float32')
        marks.append((at/SR,(at+len(y))/SR,line));out.extend([y,np.zeros(2400,dtype='float32')]);at+=len(y)+2400
    if not out:raise ValueError('第 %d 镜没有可读的中文旁白'%(i+1))
    frames=math.ceil((at+4800)*FPS/SR)
    return np.pad(np.concatenate(out),(0,frames*(SR//FPS)-at)),frames,marks
def stamp(s):
    t=round(s*1000);return '%02d:%02d:%02d,%03d'%(t//3600000,t//60000%60,t//1000%60,t%1000)
def run(args,tick):
    with subprocess.Popen(args,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW) as proc:
        try:
            while True:
                try:_,err=proc.communicate(timeout=.4);break
                except subprocess.TimeoutExpired:tick()
            if proc.returncode:raise ValueError('合成失败 '+err.decode('utf8','replace')[-500:])
        finally:
            if proc.poll() is None:proc.kill()
def overlay(img):
    a=np.asarray(img);alpha=cv2.cvtColor(a[:,:,3],cv2.COLOR_GRAY2RGB)
    return cv2.multiply(a[:,:,:3],alpha,scale=1/255),255-alpha
def paste(buf,layer):
    rgb,mask=layer
    cv2.multiply(buf,mask,buf,scale=1/255);cv2.add(buf,rgb,buf)
def frames(p,i,n,marks,pipe,tick):
    w,h=size(p);shot=p['shots'][i];path=media(p,shot['asset'])
    fg=overlay(plate(w,h,p,i));captions=[]
    if p['subs']:
        for start,end,s in marks:
            sub=caption(w,h,s);x=(w-sub.width)//2;y=int(h*(.91 if w>h else .84))-sub.height
            if x<0:raise ValueError('字幕过长，请用标点把旁白分开')
            captions.append((round(start*FPS),round(end*FPS),x,y,overlay(sub)))
    moving=path and path.suffix in ('.mp4','.mov','.m4v','.webm')
    src=None
    if moving:
        src=cv2.VideoCapture(str(path));rate=src.get(cv2.CAP_PROP_FPS) or 24
        if not src.isOpened() or rate>240:raise ValueError('无法读取视频素材')
        pos=-1
    else:base=np.asarray(still(path,shot['style'],w,h,i))
    try:
        for k in range(n):
            if k%12==0:tick(k/n)
            t=k/max(n-1,1)
            if moving:
                while pos<int(k*rate/FPS):
                    ok,b=src.read()
                    if not ok:
                        src.set(cv2.CAP_PROP_POS_FRAMES,0);ok,b=src.read()
                        if not ok:raise ValueError('素材解码失败，请换用 H.264 视频')
                    pos+=1
                H,W=b.shape[:2];scale=max(w/W,h/H);cx,cy=int(w/scale),int(h/scale)
                a=cv2.cvtColor(cv2.resize(b[(H-cy)//2:(H-cy)//2+cy,(W-cx)//2:(W-cx)//2+cx],(w,h)),cv2.COLOR_BGR2RGB)
            else:
                z=1+.085*(t if i%2==0 else 1-t)
                a=cv2.warpAffine(base,np.float32([[z,0,(1-z)*w*.67],[0,z,(1-z)*h*.43]]),(w,h))
                if not path and shot['style'] not in ['paper','city']:
                    for j in range(36):
                        u=int((j*.618034+k*.00022)%1*w);v=int((j*j*.7548+.85-k*.00042)%1*h*.78)
                        val=int(140+92*math.sin(j+k/17))
                        cv2.circle(a,(u,v),1+(j%8==0),(val,val,min(255,val+20)),-1,cv2.LINE_AA)
            if p['titles']:paste(a,fg)
            for start,end,x,y,layer in captions:
                if start<=k<end:
                    rh,rw=layer[0].shape[:2];paste(a[y:y+rh,x:x+rw],layer);break
            if k<5 or k>n-6:cv2.convertScaleAbs(a,a,alpha=min(k+1,n-k)/6)
            pipe.write(memoryview(a))
    finally:
        if src:src.release()
def build(p,update):
    root=folder(p);w,h=size(p);seq=[];clock=0;capt=[];meta=[];n=len(p['shots'])
    ver=time.strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:4]
    dist=root/'exports'/ver;dist.mkdir(parents=True)
    try:
        with sf.SoundFile(dist/'旁白.wav','w',SR,1) as f:
            for i,s in enumerate(p['shots']):
                say=lambda:update(34+int(i/n*24),f'中文配音   {i+1} / {n}')
                y,count,marks=audio(p,i,say)
                f.write(y)
                for start,end,text in marks:capt.append(f'{len(capt)+1}\n{stamp(clock+start)} --> {stamp(clock+end)}\n{text}\n\n')
                seq.append((count,marks));meta.append(dict(start=round(clock,4),duration=round(count/FPS,4)))
                clock+=count/FPS
        (dist/'字幕.srt').write_text(''.join(capt),encoding='utf-8-sig')
        (dist/'旁白.txt').write_text('\n\n'.join(s['text'] for s in p['shots']),encoding='utf-8-sig')
        (dist/'资料.txt').write_text(p['notice']+'\n'+p['notes']+'\n\n'+'\n\n'.join(r['title']+'\n'+r['url']+'\n'+r['excerpt'] for r in p['refs']),encoding='utf-8-sig')
        (dist/'分镜.json').write_text(json.dumps(dict(p,timeline=meta),ensure_ascii=False,indent=2),encoding='utf8')
        preview(p,0,True).save(dist/'封面.jpg',quality=96)
        update(58,'正在编码画面')
        base=['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y']
        args=base+['-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r',str(FPS),'-i','pipe:0','-pix_fmt','yuv420p','-c:v','libx264','-threads','6','-preset','veryfast','-crf','18',str(dist/'raw.mp4')]
        with (dist/'encode.log').open('wb') as err:
            proc=subprocess.Popen(args,stdin=subprocess.PIPE,stderr=err,creationflags=subprocess.CREATE_NO_WINDOW)
            try:
                for i,(count,marks) in enumerate(seq):
                    frames(p,i,count,marks,proc.stdin,lambda t:update(58+int((i+t)/n*36),f'合成画面   {i+1} / {n}'))
                proc.stdin.close()
                if proc.wait():raise RuntimeError('FFmpeg 视频编码失败')
            finally:
                if proc.poll() is None:proc.kill();proc.wait()
        update(95,'正在混音并校验成片')
        args=base+['-i',str(dist/'raw.mp4'),'-i',str(dist/'旁白.wav')]
        if p['music']:
            args+=['-stream_loop','-1','-i',str(media(p,p['music'])),'-filter_complex',f"[2:a]volume={p['volume']/100},afade=t=out:st={max(0,clock-1.5)}:d=1.5[bg];[1:a][bg]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.97[m]",'-map','0:v','-map','[m]']
        else:args+=['-map','0:v','-map','1:a']
        movie=dist/'成片.mp4'
        run(args+['-c:v','copy','-c:a','aac','-b:a','160k','-ar','48000','-movflags','+faststart',str(movie)],lambda:update(96,'正在混音'))
        probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(movie)],creationflags=subprocess.CREATE_NO_WINDOW))
        if len(probe['streams'])!=2 or any(abs(float(s['duration'])-clock)>.13 for s in probe['streams']):raise ValueError('成片音画时长校验未通过')
        (dist/'raw.mp4').unlink();(dist/'encode.log').unlink()
        return dict(version=ver,timeline=meta,length=round(clock,3),rev=p['rev'])
    except Exception:
        shutil.rmtree(dist,ignore_errors=True)
        raise
