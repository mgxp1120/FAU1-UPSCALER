import argparse,glob,io,os,random,time,numpy as np,torch,torch.nn as nn,torch.nn.functional as F
from PIL import Image,ImageFilter
class Net(nn.Module):
    """FAU1: resíduo sobre bicúbico, sub-pixel x2."""
    def __init__(s,c,n):
        super().__init__(); L=[nn.Conv2d(3,c,3,1,1),nn.PReLU(c)]
        for _ in range(n): L+=[nn.Conv2d(c,c,3,1,1),nn.PReLU(c)]
        L+=[nn.Conv2d(c,12,3,1,1)]; nn.init.zeros_(L[-1].weight); nn.init.zeros_(L[-1].bias)
        s.body=nn.Sequential(*L)
    def forward(s,x):
        return (F.interpolate(x,scale_factor=2,mode='bilinear',align_corners=False)+F.pixel_shuffle(s.body(x),2)).clamp(0,1)
CFG={'leve':(12,2),'alta':(24,4)}
def tensor(i): return torch.from_numpy(np.array(i,np.float32)/255).permute(2,0,1)
def degrade(h):
    w=h.size[0]; l=h
    if random.random()<.3: l=l.filter(ImageFilter.GaussianBlur(random.random()))
    l=l.resize((w//2,w//2),random.choice([Image.BILINEAR,Image.BICUBIC,Image.LANCZOS,Image.BOX]))
    if random.random()<.4:
        b=io.BytesIO(); l.save(b,'JPEG',quality=random.randint(60,95)); l=Image.open(b).convert('RGB')
    return l
def batch(imgs,n=12,s=64):
    L,H=[],[]
    for _ in range(n):
        im=random.choice(imgs); k=min(im.size); c=random.randint(s,min(k,s*2))
        x,y=random.randint(0,im.width-c),random.randint(0,im.height-c)
        h=im.crop((x,y,x+c,y+c)).resize((s,s),Image.LANCZOS).rotate(90*random.randrange(4))
        L.append(tensor(degrade(h)));H.append(tensor(h))
    return torch.stack(L),torch.stack(H)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--data',default='training/data');a.add_argument('--model',default='leve',choices=CFG)
    a.add_argument('--iters',type=int,default=100000);a.add_argument('--seconds',type=int,default=10**9);a=a.parse_args()
    dev='cuda' if torch.cuda.is_available() else 'cpu'
    imgs=[Image.open(f).convert('RGB') for f in glob.glob(a.data+'/**/*.*',recursive=True) if f.lower().endswith(('jpg','png','jpeg'))]
    net=Net(*CFG[a.model]).to(dev);opt=torch.optim.Adam(net.parameters(),5e-4);it=0;ck=f'models/{a.model}.pt'
    if os.path.exists(ck): d=torch.load(ck,map_location=dev);net.load_state_dict(d['net']);opt.load_state_dict(d['opt']);it=d['it']
    t=time.time()
    while it<a.iters and time.time()-t<a.seconds:
        l,h=(v.to(dev) for v in batch(imgs));y=net(l)
        loss=torch.sqrt((y-h)**2+1e-6).mean()+.1*(y.diff(dim=3)-h.diff(dim=3)).abs().mean()+.1*(y.diff(dim=2)-h.diff(dim=2)).abs().mean()
        opt.zero_grad();loss.backward();torch.nn.utils.clip_grad_norm_(net.parameters(),.5);opt.step();it+=1
        if it%500==0 or it==a.iters: torch.save(dict(net=net.state_dict(),opt=opt.state_dict(),it=it),ck)
    torch.save(dict(net=net.state_dict(),opt=opt.state_dict(),it=it),ck)
    net.eval().cpu();torch.onnx.export(net,torch.zeros(1,3,360,640),f'models/{a.model}.onnx',input_names=['x'],output_names=['y'],dynamic_axes={'x':{2:'h',3:'w'},'y':{2:'H',3:'W'}},opset_version=17,dynamo=False)
    print(a.model,'iterações',it,'loss',float(loss))
