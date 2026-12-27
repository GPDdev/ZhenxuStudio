import os,subprocess,sys,time,webbrowser,shutil
from pathlib import Path
import requests
root=Path(__file__).resolve().parent
os.chdir(root)
url='http://127.0.0.1:18736'
sess=requests.Session()
sess.trust_env=False
def alive():
    try:return sess.get(url+'/api/state',timeout=.6).json().get('name')=='frame-local-01'
    except requests.RequestException:return False
if not alive():
    if not all(shutil.which(i) for i in ('ffmpeg','ffprobe')):raise SystemExit('需要 FFmpeg 和 FFprobe，请检查 PATH 环境变量')
    print('Starting local studio ...')
    pythonw=Path(sys.executable).with_name('pythonw.exe')
    with open('运行日志.txt','ab') as log:
        child=subprocess.Popen([str(pythonw),'-X','utf8','studio.py','--no-browser'],creationflags=subprocess.CREATE_NO_WINDOW,stdin=subprocess.DEVNULL,stdout=log,stderr=log)
    for _ in range(65):
        if alive():break
        if child.poll() is not None:raise SystemExit('启动失败，请查看文件夹中的运行日志.txt')
        time.sleep(.2)
    else:raise SystemExit('等待本地服务超时，请查看运行日志.txt')
if '--no-browser' not in sys.argv:webbrowser.open(url)
print(url)
