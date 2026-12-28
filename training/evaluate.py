import glob,sys,time,numpy as np,onnxruntime as ort
from PIL import Image
from skimage.metrics import peak_signal_noise_ratio as psnr,structural_similarity as ssim
files=[f for f in sorted(glob.glob(sys.argv[1]+'/*.png')) if not f.endswith(('_pr.png','_ft.png'))]
for m in ['bicubico','leve','alta']:
    s=None if m=='bicubico' else ort.InferenceSession(f'models/{m}.onnx',providers=['CPUExecutionProvider'])
    r=[]
    for f in files:
        h=Image.open(f).convert('RGB');h=h.crop((0,0,h.width//2*2,h.height//2*2));l=h.resize((h.width//2,h.height//2),Image.BICUBIC);t=time.time()
        if s: o=s.run(None,{'x':(np.array(l,np.float32)/255).transpose(2,0,1)[None]})[0][0].transpose(1,2,0);o=(o*255+.5).astype(np.uint8)
        else: o=np.array(l.resize(h.size,Image.BICUBIC))
        r.append((psnr(np.array(h),o),ssim(np.array(h),o,channel_axis=2),time.time()-t))
    print(m,len(files),'imagens PSNR %.2f SSIM %.4f tempo %.3fs'%tuple(np.mean(r,0)))
