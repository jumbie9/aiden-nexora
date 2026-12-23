"""Train Aiden Vision Mini on original synthetic landscape scenes.
No network, no external images and no third-party model weights.
The model is a conditional neural generator with a learned low-rank RGB decoder.
"""
from pathlib import Path
import json, hashlib, time
import numpy as np
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parent
W,H=96,64
SUBJECTS=["tree","forest","mountains","sunset"]
TIMES=["day","dusk","night"]
SEED=42124
RANK=64
rng=np.random.default_rng(SEED)
X,Y=np.meshgrid(np.linspace(0,1,W,dtype=np.float32),np.linspace(0,1,H,dtype=np.float32))

def render_teacher(subject,t,latent):
    a,b,c,d,e,f=latent
    palettes=[[(.49,.71,.82),(.94,.89,.69),(.43,.65,.67),(.32,.53,.45),(.16,.35,.30),(.99,.95,.73)],
              [(.23,.24,.42),(.96,.59,.37),(.50,.42,.52),(.37,.44,.45),(.18,.29,.32),(1,.85,.55)],
              [(.07,.13,.27),(.26,.39,.52),(.22,.34,.47),(.15,.30,.35),(.08,.20,.25),(.84,.90,.91)]]
    sky,low,far,mid,near,sun=map(lambda x:np.array(x,np.float32),palettes[t])
    grad=Y[:,:,None]**.8
    im=sky[None,None,:]*(1-grad)+low[None,None,:]*grad
    def blend(mask,color):
        nonlocal im
        mask=np.clip(mask,0,1)[:,:,None];im=im*(1-mask)+np.array(color,dtype=np.float32)*mask
    sx=.73+.075*a;sy=(.22 if t!=1 else .38)+.055*b
    if subject==3:sy=.43+.045*b
    rad=.092+.013*c
    circle=np.sqrt(((X-sx)*W/H)**2+(Y-sy)**2)
    blend((rad-circle)*H+0.5,sun)
    if t==2:blend(((rad*.82)-np.sqrt(((X-sx-.027)*W/H)**2+(Y-sy+.025)**2))*H+.5,sky*.89+low*.11)
    if subject==2:
        for k in range(3):
            cx=[.17,.49,.80][k]+.05*a
            peak=[.34,.17,.30][k]+.07*b+.035*c*k
            base=.71+.025*d
            half=.27+.035*e
            contour=peak+np.abs(X-cx)*(base-peak)/half
            mask=(Y-contour)*H+.5
            color=far*(.84+.09*k)
            blend(mask*(Y<base),color)
            snow=(*[.84,.88,.89],)
            blend(np.clip(mask,0,1)*np.clip((peak+.128+.025*f-Y)*H+.5,0,1),snow)
    for j,(base,amplitude,col) in enumerate([(.64,.045,far),(.74,.045,mid),(.86,.038,near)]):
        line=base+.018*b+amplitude*np.sin(X*(5+j*1.4)+a*.65+j)+.009*np.sin(X*16+j*2)
        blend((Y-line)*H+.5,col)
    def tree(cx,base,size,pine):
        trunk=np.array([.20,.20,.17]) if t==2 else np.array([.35,.25,.19])
        blend(np.minimum((size*.038-np.abs(X-cx))*W,(Y-(base-size*.53))*H+.5)*np.clip((base-Y)*H+.5,0,1),trunk)
        if pine:
            for k in range(4):
                top=base-size*(.98-k*.165)
                bot=top+size*.34
                hw=size*(.12+.038*k)
                triangle=np.minimum((Y-top)*H,((Y-top)/(bot-top)*hw-np.abs(X-cx))*W)
                blend(np.clip(triangle+.4,0,1)*np.clip((bot-Y)*H+.5,0,1),near*(1.0+k*.14))
        else:
            colors=[near*.85,mid*.80+near*.20,mid*.95]
            for k,(dx,dy,rr) in enumerate([(-.13,-.60,.18),(.13,-.61,.19),(0,-.78,.21),(0,-.55,.23),(-.11,-.74,.15),(.12,-.73,.15)]):
                q=np.sqrt(((X-cx-dx*size)*W/H)**2+(Y-base-dy*size)**2)
                blend((rr*size-q)*H+.5,colors[k%3])
    if subject==0:tree(.43+.07*a,.94,.74+.055*b,False)
    if subject==1:
        for k in range(7):
            cx=.03+k*.157+.012*a;size=.36+.035*np.sin(k*2+e)+.035*b
            tree(cx,.84,size,True)
        for k in range(4):
            cx=.04+k*.29+.04*c
            tree(cx,.99,.60+.055*d+.055*np.cos(k*3+f),True)
    return np.clip(im,0,1).astype(np.float32)

def samples(n,random):
    feats=[];imgs=[]
    for s in range(len(SUBJECTS)):
        for t in range(len(TIMES)):
            for i in range(n):
                z=random.uniform(-1,1,6).astype(np.float32)
                v=np.zeros(13,np.float32);v[s]=1;v[4+t]=1;v[7:]=z
                feats.append(v);imgs.append(render_teacher(s,t,z).ravel())
    return np.stack(feats),np.stack(imgs)

def main():
    start=time.time();rank=32
    features,images=samples(112,rng)
    test_features,test_images=samples(12,rng)
    models=[];preds=[];targets=[]
    for subject,name in enumerate(SUBJECTS):
        train=features[:,subject]==1;valid=test_features[:,subject]==1
        feats=features[train,4:];img=images[train]
        mean=img.mean(axis=0);centered=img-mean
        omega=rng.normal(size=(centered.shape[1],rank+8)).astype(np.float32)
        Q,_=np.linalg.qr(centered@omega)
        for _ in range(2):Q,_=np.linalg.qr(centered@(centered.T@Q))
        _,_,vt=np.linalg.svd(Q.T@centered,full_matrices=False)
        basis=vt[:rank].astype(np.float32)
        latent=centered@basis.T;scale=np.maximum(latent.std(axis=0),.02);target=latent/scale
        dims=[9,96,96,rank]
        weights=[(rng.normal(size=(i,o))*np.sqrt(2/i)).astype(np.float32) for i,o in zip(dims,dims[1:])]
        biases=[np.zeros(o,np.float32) for o in dims[1:]]
        params=[p for pair in zip(weights,biases) for p in pair]
        m=[np.zeros_like(p) for p in params];v=[np.zeros_like(p) for p in params]
        for step in range(1,2401):
            idx=rng.integers(0,len(feats),96);act=[feats[idx]]
            for j,(w,b) in enumerate(zip(weights,biases)):
                u=act[-1]@w+b;act.append(np.maximum(u,0) if j<2 else u)
            grad=2*(act[-1]-target[idx])/act[-1].size;gs=[]
            for j in range(2,-1,-1):
                gs[0:0]=[act[j].T@grad,grad.sum(axis=0)]
                if j:grad=(grad@weights[j].T)*(act[j]>0)
            lr=.0025 if step<1600 else .001
            for i,(p,g) in enumerate(zip(params,gs)):
                m[i]=.9*m[i]+.1*g;v[i]=.999*v[i]+.001*g*g
                p-=lr*(m[i]/(1-.9**step))/(np.sqrt(v[i]/(1-.999**step))+1e-8)
        decoder=(basis*scale[:,None]).astype(np.float32)
        # Quantize learned tensors to int16 with per-tensor scales. Inference dequantizes
        # the actual serialized weights; validation below uses that exact representation.
        arrays=[*params,mean,decoder]
        buffers=[];scales=[];decoded=[]
        for a in arrays:
            qscale=max(float(np.max(np.abs(a)))/32760,1e-10)
            q=np.round(a/qscale).astype("<i2");buffers.append(q.tobytes());scales.append(qscale);decoded.append(q.astype(np.float32)*qscale)
        binary=b"".join(buffers);out=ROOT/f"vision-mini-{name}-v1.i16";out.write_bytes(binary)
        def infer(f):
            h=f
            for j in range(3):h=h@decoded[2*j]+decoded[2*j+1];h=np.maximum(h,0) if j<2 else h
            return np.clip(h@decoded[-1]+decoded[-2],0,1)
        pred=infer(test_features[valid,4:]);actual=test_images[valid]
        rmse=float(np.sqrt(np.mean((pred-actual)**2)));baseline=float(np.sqrt(np.mean((mean-actual)**2)))
        preds.append(pred);targets.append(actual)
        models.append({"id":"aiden-vision-"+name+"-v1","subject":name,"dims":dims,"weight_file":out.name,"sha256":hashlib.sha256(binary).hexdigest(),"bytes":len(binary),"scales":scales,"training":{"samples":len(img),"held_out_samples":len(actual),"steps":2400,"held_out_rgb_rmse":round(rmse,5),"mean_image_baseline_rmse":round(baseline,5)}})
        print(name,"held-out RMSE",rmse,"baseline",baseline,"bytes",len(binary),flush=True)
    pred=np.concatenate(preds);actual=np.concatenate(targets)
    manifest={"schema":1,"id":"aiden-vision-mini-v1","description":"Four conditional neural landscape generators trained on original synthetic scenes","width":W,"height":H,"subjects":SUBJECTS,"times":TIMES,"encoding":"int16-le-per-tensor-scale","models":models,"training":{"seed":SEED,"samples":len(features),"held_out_samples":len(test_features),"steps_per_model":2400,"held_out_rgb_rmse":round(float(np.sqrt(np.mean((pred-actual)**2))),5),"source":"Original synthetic procedural training scenes; no external training images"}}
    (ROOT/"vision-mini-v1.json").write_text(json.dumps(manifest,indent=2)+"\n")
    sheet=Image.new("RGB",(4*W*3,3*(H*3+24)+32),"#101b25")
    d=ImageDraw.Draw(sheet);d.text((8,8),"Aiden Vision Mini: quantized neural inference on held-out inputs",fill="white")
    for t in range(3):
        for s in range(4):
            idx=(s*3+t)*12
            img=Image.fromarray(np.round(pred[idx].reshape(H,W,3)*255).astype(np.uint8)).resize((W*3,H*3),Image.Resampling.BICUBIC)
            sheet.paste(img,(s*W*3,32+t*(H*3+24)));d.text((s*W*3+7,32+t*(H*3+24)+H*3+3),SUBJECTS[s]+" / "+TIMES[t],fill="white")
    sheet.save(ROOT/"vision-test-contact-sheet.png")
    print(json.dumps(manifest["training"],indent=2),f"seconds {time.time()-start:.1f}",flush=True)
if __name__=="__main__":main()
