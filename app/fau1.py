import ctypes as C,os,sys,threading,time,tkinter as tk
from tkinter import ttk
from ctypes import wintypes as W
import numpy as np,cv2,dxcam,onnxruntime as ort
u=C.windll.user32; C.windll.shcore.SetProcessDpiAwareness(2)
u.SetWindowPos.argtypes=[W.HWND,W.HWND,C.c_int,C.c_int,C.c_int,C.c_int,W.UINT]
ROOT=getattr(sys,'_MEIPASS',os.path.join(os.path.dirname(__file__),'..'))
MODES={'Nativa da janela':None,'Qualidade':5/6,'Balanceado':2/3,'Desempenho':1/2,'Máximo':1/3}
stop=threading.Event(); status='Parado'
def windows():
    r={}
    def cb(h,_):
        b=C.create_unicode_buffer(256);u.GetWindowTextW(h,b,256)
        if u.IsWindowVisible(h) and b.value and b.value!='FAU1': r[f'{b.value} [{h}]']=h
        return True
    u.EnumWindows(C.WINFUNCTYPE(W.BOOL,W.HWND,W.LPARAM)(cb),0);return r
def client(h):
    r=W.RECT();u.GetClientRect(h,C.byref(r));return r.right,r.bottom
def resize(hwnd,factor,sw,sh):
    """Redimensiona a área útil do jogo, mantendo a proporção."""
    u.ShowWindow(hwnd,9);time.sleep(.3)
    old=W.RECT();u.GetWindowRect(hwnd,C.byref(old));cw,ch=client(hwnd)
    if not cw or not ch: raise RuntimeError('janela sem área visível')
    k=min(sw/cw,sh/ch)*factor;tw,th=round(cw*k),round(ch*k)
    bw,bh=old.right-old.left-cw,old.bottom-old.top-ch
    u.SetWindowPos(hwnd,0,0,0,tw+bw,th+bh,0x14);time.sleep(.8)
    aw,ah=client(hwnd)
    note='' if abs(aw-tw)<=2 and abs(ah-th)<=2 else f' | jogo recusou {tw}x{th}'
    return old,note
def run(hwnd,mode):
    global status
    cam=None;old=None;note=''
    try:
        so=ort.SessionOptions();so.enable_mem_pattern=False;so.execution_mode=ort.ExecutionMode.ORT_SEQUENTIAL
        s=ort.InferenceSession(os.path.join(ROOT,'models','leve.onnx'),so,providers=['DmlExecutionProvider','CPUExecutionProvider'])
        sw,sh=u.GetSystemMetrics(0),u.GetSystemMetrics(1);cam=dxcam.create(output_color='RGB')
        if MODES[mode]: old,note=resize(hwnd,MODES[mode],sw,sh)
        cv2.namedWindow('FAU1 out',cv2.WINDOW_NORMAL);cv2.setWindowProperty('FAU1 out',cv2.WND_PROP_FULLSCREEN,1);cv2.waitKey(1)
        o=u.FindWindowW(None,'FAU1 out')
        # fora da captura, cliques atravessam, sem roubar foco
        if not u.SetWindowDisplayAffinity(o,0x11): raise RuntimeError('o Windows não permitiu ocultar a saída da captura (requer Windows 10 2004+)')
        u.SetWindowLongW(o,-20,u.GetWindowLongW(o,-20)|0x80000|0x20|0x8000000)
        u.SetLayeredWindowAttributes(o,0,255,2);u.SetForegroundWindow(hwnd)
        u.SetWindowPos(o,-1,0,0,0,0,0x13)  # sempre acima do jogo
        n,t0=0,time.time()
        while not stop.is_set() and u.IsWindow(hwnd) and not u.GetAsyncKeyState(0x79)&0x8000:
            r=W.RECT();p=W.POINT();u.GetClientRect(hwnd,C.byref(r));u.ClientToScreen(hwnd,C.byref(p))
            box=(max(p.x,0),max(p.y,0),min(p.x+r.right,sw),min(p.y+r.bottom,sh))
            f=cam.grab(region=box) if box[2]>box[0] and box[3]>box[1] else None
            if f is None: cv2.waitKey(1);continue
            h,w=f.shape[:2];k=min(sw/w,sh/h);ow,oh=int(w*k),int(h*k)
            ai=not u.GetAsyncKeyState(0x78)&0x8000  # segurar F9 = sem IA
            t=time.perf_counter()
            y=s.run(None,{'x':f.transpose(2,0,1)[None].astype(np.float32)/255})[0][0]
            ms=(time.perf_counter()-t)*1000
            out=(y.transpose(1,2,0)*255+.5).astype(np.uint8) if ai else f
            img=cv2.resize(out,(ow,oh),interpolation=cv2.INTER_AREA if out.shape[1]>ow else cv2.INTER_CUBIC)
            img=cv2.copyMakeBorder(img,(sh-oh)//2,sh-oh-(sh-oh)//2,(sw-ow)//2,sw-ow-(sw-ow)//2,0)
            cv2.imshow('FAU1 out',img[:,:,::-1]);cv2.waitKey(1);n+=1
            if time.time()-t0>=1:
                status=f'{n/(time.time()-t0):.1f} FPS apresentados | IA {ms:.1f} ms | {f.shape[1]}x{f.shape[0]} → {ow}x{oh} | {s.get_providers()[0]}{note}';n,t0=0,time.time()
        status='Parado'
    except Exception as e: status=f'Erro: {e}'
    finally:
        cv2.destroyAllWindows()
        if cam: cam.release()
        if old and u.IsWindow(hwnd): u.SetWindowPos(hwnd,0,old.left,old.top,old.right-old.left,old.bottom-old.top,0x14)
app=tk.Tk();app.title('FAU1');app.configure(bg='#111')
tk.Label(app,text='FAU1',font=('Segoe UI',24,'bold'),bg='#111',fg='#6cf').pack(pady=8)
win=ttk.Combobox(app,width=60,state='readonly');win.pack(padx=12)
m=ttk.Combobox(app,values=list(MODES),state='readonly');m.current(0);m.pack(pady=6)
ws={};th=None
def refresh(): ws.clear();ws.update(windows());win['values']=list(ws)
def start():
    global th
    if win.get() and not (th and th.is_alive()):
        stop.clear();th=threading.Thread(target=run,args=(ws[win.get()],m.get()),daemon=True);th.start()
for txt,fn in [('Atualizar janelas',refresh),('INICIAR',start),('PARAR (F10)',stop.set)]: tk.Button(app,text=txt,command=fn,width=22).pack(pady=2)
lb=tk.Label(app,bg='#111',fg='white');lb.pack(pady=8)
def tick(): lb['text']=status;app.after(300,tick)
refresh();tick();app.mainloop();stop.set()
