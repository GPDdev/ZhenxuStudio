"""Procedural backgrounds, chapter graphics and caption layers."""
from functools import lru_cache
from pathlib import Path
import numpy as np, cv2, math
from PIL import Image,ImageFont,ImageDraw,ImageOps
cv2.setNumThreads(3)
STYLES={'aurora':'极光山谷','solar':'太阳风','planet':'行星轨道','stars':'星河','city':'城市夜景','mesh':'连接网络','mountain':'青山','sea':'潮汐','paper':'档案纸','rays':'光谱'}
def auto_style(text,i):
    for words,s in [('太阳 日冕 恒星 耀斑','solar'),('磁场 地球 行星 月球 卫星','planet'),('极光 北极 南极 绿色','aurora'),('颜色 光谱 光线 光波','rays'),('星空 天空 天文 宇宙 银河 星空','stars'),('海 浪 湖 水 河','sea'),('山 林 自然 气候 动物','mountain'),('城市 校园 大学 建筑 夜晚 交通 高校 同学 新生 毕业生','city'),('网络 数字 互联网 智能 计算机 算法 数据 论坛 群聊 微信 发帖 对话','mesh'),('历史 档案 纸 过去 书','paper')]:
        if any(w in text for w in words.split()):return s
    return ['mountain','mesh','city','sea','paper','stars','rays'][i%7]

@lru_cache(8)
def background(style,wide,seed):
    W,H=(1600,900) if wide else (900,1600)
    rng=np.random.default_rng(215+seed)
    x,y=np.meshgrid(np.linspace(0,1,W,dtype='f'),np.linspace(0,1,H,dtype='f'))
    def col(c):return np.array(list(bytes.fromhex(c)),dtype='f')
    colors={'solar':('0b0d21','5b2437'),'planet':('050817','162c56'),'aurora':('050c27','196383'),'stars':('04071b','543973'),'city':('0d142e','e98660'),'mesh':('061724','144960'),'sea':('021937','32b6c1'),'mountain':('193957','f4b675'),'paper':('261f21','926047'),'rays':('0b0d1c','231c47')}
    a,b=map(col,colors[style]); im=a+(b-a)*y[:,:,None]
    def mix(c,alpha):
        nonlocal im
        im+=(col(c)-im)*np.clip(alpha,0,1)[:,:,None]
    def glow(c,alpha):
        nonlocal im
        im+=col(c)*alpha[:,:,None]
    def radial(u,v):return np.sqrt(((x-u)*W/min(W,H))**2+((y-v)*H/min(W,H))**2)
    def sky(n):
        for _ in range(n):
            u,v=rng.integers(W),rng.integers(H)
            k=rng.random()
            cv2.circle(im,(u,v),int(k**10*2),tuple(map(float,(np.array([195,228,255])*(k*.77+.23)))),-1)
            if k>.993:
                im[max(0,v-4):v+5,u]+=65;im[v,max(0,u-3):u+4]+=65
    if style in ('aurora','stars','solar','planet'):sky(1900)
    if style=='aurora':
        for i,c in enumerate(['863ee9','227aba','23ffc1','6bffae']):
            u=x+.12*np.sin(5*y+1)+y*.16
            v=.34+.073*i+.10*np.sin(6*u+seed*.35)+.043*np.sin(14*u+2)+.015*np.cos(30*u+4*i)
            z=v-y
            fold=.64+.2*np.sin(53*u+4*i)+.08*np.sin(208*u+np.sin(36*u)*4)+.09*np.sin(593*u+2)+.055*np.cos(1213*u)
            glow(c,fold*np.exp(-abs(z)*np.where(z<0,68.,8+i*2))*(.57+i*.13))
        glow('45b9aa',np.exp(-7*abs(y-.68))*.48)
    if style=='stars':
        for i in range(5):
            t=y+.65*x-.78+.05*np.cos(x*9+i)
            glow(['283aca','6f2f71','248ad2','aa506a','efa268'][i],np.exp(-t*t*(16+i*30))*(.15+.14*np.sin(30*x+y*28+i)))
        for _ in range(15000):
            u=rng.random();v=.78-.65*u+rng.normal(0,.072)
            if 0<v<1:im[int(v*H),int(u*W)]+=rng.random()*160
    if style=='solar':
        d=radial(.79,.41); t=np.arctan2((y-.41)*H,(x-.79)*W)
        m=np.sin(t*72+np.sin(t*19+d*8))*np.sin(t*119+d*3)
        glow('ff6a24',np.exp(-abs(d-.265)*(11+4*m))*(1.4+.3*m))
        mix('f65720',d<.26)
        glow('ffce47',np.clip(1-d*2+rng.normal(0,.13,d.shape),0,1)*(d<.26))
        glow('fff38a',np.exp(-abs(d-.262)*240))
        for _ in range(760):
            u,v=rng.integers(W),rng.integers(H)
            if d[v,u]>.32: cv2.line(im,(u,v),(u+rng.integers(2,22),v+int((.45-v/H)*16)),(196.,108.,51.),1)
    if style=='planet':
        d=radial(.70,.62)
        glow('3389ed',.95*np.exp(-abs(d-.373)*24))
        mix('070e20',d<.37)
        light=np.clip(.8-x+.39-y*.54,0,.6)*1.7
        cloud=(np.sin(x*42+np.sin(y*43)*3)+np.cos(y*69+np.sin(x*49)*2)+np.sin(y*199+x*94))*.12
        glow('669fe3',light*(d<.37)*(.7+cloud))
        glow('98f8ff',np.exp(-abs(d-.37)*300))
        for r in (.45,.51,.66):glow('5acccb',np.exp(-abs(d-r)*650)*.6)
    if style in ('mountain','aurora'):
        if style=='mountain':
            d=radial(.71,.37); glow('e48842',np.exp(-d*5));mix('fff1c6',d<.078)
        for j,c in enumerate(['294b65','16344c','122639','091826','040d1c']):
            h=(.61 if style=='aurora' else .47)+j*.082+np.sin(x[0]*9+1.6*j+seed)*.073
            for k in [5,10,22,60,110,225,520]:
                h+=np.interp(x[0],np.linspace(0,1,k),rng.uniform(-1,1,k))*.19/k**.48
            mix(c,y>h)
            if j in (3,4):
                for u in range(0,W,3):
                    v=int(h[u]*H);s=int(rng.integers(5,65)*(1 if j==4 else .35))
                    cv2.fillPoly(im,[np.int32([(u-s//5,v+5),(u,v-s),(u+s//5,v+5)])],tuple(map(float,col(c))))
    if style=='city':
        glow('fb8149',np.exp(-radial(.65,.58)*4));sky(290)
        for j,c in enumerate(['473457','222138','101529']):
            u=0
            while u<W:
                w=int(rng.integers(25,72))*(j+1);h=int(rng.uniform(.22,.64)*H/(1+j*.35))
                im[-h:,u:u+w]=col(c); im[-h-10:-h,u+5:u+w//2]=col(c)
                for v in range(H-h+12,H,14+j*4):
                    for k in range(u+6,u+w-6,9+j*4):
                        if rng.random()>.66:im[v:v+6,k:k+4+j*2]=col(rng.choice(['ffca7b','7799be','cf8060']))*rng.uniform(.28,.98)
                u+=w+int(rng.integers(1,12))
    if style=='mesh':
        pts=rng.random((150,2))*[W,H]
        for p in pts:
            for q in pts[np.argsort(np.linalg.norm(pts-p,axis=1))[1:5]]:
                cv2.line(im,tuple(p.astype(int)),tuple(q.astype(int)),(25.,96.,120.),1)
        for p in pts:cv2.circle(im,tuple(p.astype(int)),int(rng.integers(1,6)),(85.,211.,219.),-1)
        glow('188b97',np.exp(-radial(.75,.42)*4))
    if style=='sea':
        for i in range(40):
            t=.26+i*.027+.055*np.sin(x*6+i*.19)+.02*np.cos(15*x+i*.17)
            mix('073b5a',(y>t)*.13);glow('5ad6ce',np.exp(-abs(y-t)*210)*(.45+i*.008))
    if style=='paper':
        im[::50]+=12;im[:,::50]+=12
        for j in range(3):
            u,v=int(W*(.45+j*.1)),int(H*(.15+j*.09))
            cv2.rectangle(im,(u,v),(u+340,v+498),(190.,151.,111.),2)
            for k in range(18):im[v+24+k*25:v+27+k*25,u+22:u+int(rng.integers(140,315))]+=26
    if style=='rays':
        for i,c in enumerate(['ff4144','ffa625','ffde5c','3cf5aa','388cfe','a84be9']):
            d=abs(.57-y+(x-.45)*(.16-i*.1)+.12*np.sin(5*x))
            glow(c,np.exp(-d*33)*.73+np.exp(-d*400))
    im+=rng.normal(0,2.4,(H,W,1)).astype('f')
    return Image.fromarray(np.clip(im,0,255).astype('uint8'))

@lru_cache(100)
def font(sz,b=True):
    return ImageFont.truetype('C:/Windows/Fonts/'+('msyhbd.ttc' if b else 'msyh.ttc'),max(10,int(sz)))
def wrap(s,f,m):
    lines=['']
    for c in s:
        if f.getlength(lines[-1]+c)>m and lines[-1] and c not in '，。！？、”）》：':lines.append('')
        lines[-1]+=c
    return lines
def plate(w,h,p,i,cover=False):
    landscape=w>h
    r=min(w,h)/720
    im=Image.new('RGBA',(w,h));d=ImageDraw.Draw(im)
    sh=p['shots'][i]; title=p['title'] if cover else sh['heading']
    if not p['titles'] and not cover:return im
    for j in range(w if landscape else h):
        a=int((1-j/(w if landscape else h))**1.6*180)
        d.line((j,0,j,h) if landscape else (0,j,w,j),fill=(4,11,24,a))
    left=int(w*.075)
    accent={'mint':'#91ffdf','gold':'#ffcd7c','white':'#ffffff'}[p['accent']]
    s=(83 if landscape else 68) if cover else (67 if landscape else 59)
    while True:
        f=font(s*r)
        lines=wrap(title,f,w*(.77 if landscape else .84))
        if len(lines)<=2 or s<=25:break
        s-=3
    top=int(h*(.48 if landscape else .45)-len(lines)*s*r*.65)
    tag='FRAME   /   '+str(len(p['shots'])).zfill(2) if cover else str(i+1).zfill(2)+'    /    '+str(len(p['shots'])).zfill(2)
    d.rectangle((left,top-39*r,left+38*r,top-35*r),fill=accent)
    d.text((left+54*r,top-38*r),tag,font=font(19*r),anchor='lm',fill=accent)
    for j,line in enumerate(lines):
        pos=(left,top+j*s*r*1.27)
        d.text((left+2, pos[1]+3),line,font=f,fill='#07142485',anchor='lt')
        d.text(pos,line,font=f,fill='white',anchor='lt')
    return im
def caption(w,h,txt):
    r=min(w,h)/720; f=font((31 if w>h else 38)*r)
    lines=wrap(txt,f,w*.87)
    lh=int(f.size*1.48);sw=int(max(map(f.getlength,lines))+38*r);sh=lh*len(lines)+int(15*r)
    img=Image.new('RGBA',(sw,sh));d=ImageDraw.Draw(img)
    d.rounded_rectangle((0,0,sw-1,sh-1),radius=int(9*r),fill=(4,10,19,177))
    for j,line in enumerate(lines):d.text((sw//2,int((j+.5)*lh+7*r)),line,anchor='mm',font=f,fill='white')
    return img
def still(path,style,w,h,i):
    if path and path.suffix.lower() in ['.mp4','.mov','.webm','.m4v']:
        v=cv2.VideoCapture(str(path));ok,a=v.read();v.release()
        if not ok:raise ValueError('无法打开视频素材，请换用 H.264 视频')
        im=Image.fromarray(cv2.cvtColor(a,cv2.COLOR_BGR2RGB))
    elif path:
        with Image.open(path) as photo:im=ImageOps.exif_transpose(photo).convert('RGB')
    else:im=background(style,w>h,i%5)
    return ImageOps.fit(im,(w,h),method=Image.Resampling.LANCZOS)
def composite(base,p,i,cover=False):
    im=base.copy();layer=plate(*im.size,p,i,cover);im.paste(layer,(0,0),layer);return im
