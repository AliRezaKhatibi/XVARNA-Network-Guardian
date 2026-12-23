"""XNG-FusionNet: two branches, element-wise learned gate, residual refinement.

A compact, original experimental NumPy implementation, with explicit gradients.
This classifier is for the pinned source feature schema, not the live monitor.
"""
import numpy as np

def sigmoid(x):
    return 1/(1+np.exp(-np.clip(x,-40,40)))

def relu(x):return np.maximum(x,0)

class FusionNet:
    def __init__(self,n_volume,n_behavior,width=48,seed=42,gated=True):
        if not (1<=n_volume<=128 and 1<=n_behavior<=128 and 4<=width<=256):
            raise ValueError("invalid dimensions")
        self.n_volume=n_volume;self.n_behavior=n_behavior;self.width=width;self.gated=gated
        rng=np.random.default_rng(seed)
        def weights(n,m):return (rng.standard_normal((n,m))*np.sqrt(2/n)).astype(np.float32)
        self.p={"Wv":weights(n_volume,width),"bv":np.zeros(width,np.float32),
                "Wb":weights(n_behavior,width),"bb":np.zeros(width,np.float32),
                "Wr1":weights(width,width),"br1":np.zeros(width,np.float32),
                "Wr2":weights(width,width)*.2,"br2":np.zeros(width,np.float32),
                "Wo":weights(3*width,1)*.5,"bo":np.zeros(1,np.float32)}
        if gated:self.p.update(Wg=weights(2*width,width)*.4,bg=np.zeros(width,np.float32))
    @property
    def parameters(self):return sum(v.size for v in self.p.values())
    def forward(self,x):
        p=self.p;n=self.n_volume;w=self.width
        if x.ndim!=2 or x.shape[1]!=n+self.n_behavior:raise ValueError("wrong input width")
        xv=x[:,:n];xb=x[:,n:]
        vz=xv@p["Wv"]+p["bv"];bz=xb@p["Wb"]+p["bb"]
        v=relu(vz);b=relu(bz)
        joined=np.concatenate((v,b),axis=1)
        g=sigmoid(joined@p["Wg"]+p["bg"]) if self.gated else np.full_like(v,.5)
        f=g*v+(1-g)*b
        r1=f@p["Wr1"]+p["br1"];r=relu(r1)
        hpre=f+r@p["Wr2"]+p["br2"];h=relu(hpre)
        head=np.concatenate((h,v,b),axis=1)
        z=(head@p["Wo"]+p["bo"]).ravel()
        return z,(xv,xb,vz,bz,v,b,joined,g,f,r1,r,hpre,head)
    def predict_proba(self,x,batch_size=4096):
        return np.concatenate([sigmoid(self.forward(x[i:i+batch_size])[0]) for i in range(0,len(x),batch_size)]) if len(x) else np.empty(0)
    def loss_grad(self,x,y,l2=1e-4):
        z,c=self.forward(x);p=self.p;w=self.width
        xv,xb,vz,bz,v,b,joined,g,f,r1,r,hpre,head=c
        y=y.astype(np.float32)
        loss=float(np.mean(np.logaddexp(0,z)-y*z))
        dz=((sigmoid(z)-y)/len(y)).reshape(-1,1)
        d={"Wo":head.T@dz,"bo":dz.sum(axis=0)}
        dh_all=dz@p["Wo"].T
        dh=dh_all[:,:w]*(hpre>0)
        dv=dh_all[:,w:2*w].copy();db=dh_all[:,2*w:].copy()
        d["Wr2"]=r.T@dh;d["br2"]=dh.sum(axis=0)
        dr=(dh@p["Wr2"].T)*(r1>0)
        d["Wr1"]=f.T@dr;d["br1"]=dr.sum(axis=0)
        df=dh+dr@p["Wr1"].T
        dv+=df*g;db+=df*(1-g)
        if self.gated:
            dg=df*(v-b)*g*(1-g)
            d["Wg"]=joined.T@dg;d["bg"]=dg.sum(axis=0)
            dj=dg@p["Wg"].T
            dv+=dj[:,:w];db+=dj[:,w:]
        dv*=vz>0;db*=bz>0
        d["Wv"]=xv.T@dv;d["bv"]=dv.sum(axis=0)
        d["Wb"]=xb.T@db;d["bb"]=db.sum(axis=0)
        for key in p:
            if key.startswith("W"):
                loss+=.5*l2*float(np.sum(p[key]**2));d[key]+=l2*p[key]
        return loss,d
    def fit(self,x,y,x_val,y_val,*,epochs=70,batch_size=256,lr=.002,patience=12,seed=42):
        from sklearn.metrics import average_precision_score
        if not (1<=epochs<=1000 and 1<=batch_size<=4096 and 0<lr<=.1 and 1<=patience<=100):
            raise ValueError("invalid training configuration")
        rng=np.random.default_rng(seed);m={k:np.zeros_like(v) for k,v in self.p.items()};v={k:np.zeros_like(a) for k,a in self.p.items()}
        step=0;best=-1.;best_epoch=0;best_params=None;history=[]
        for epoch in range(1,epochs+1):
            order=rng.permutation(len(y));losses=[]
            for i in range(0,len(y),batch_size):
                idx=order[i:i+batch_size];loss,grads=self.loss_grad(x[idx],y[idx]);losses.append(loss)
                norm=np.sqrt(sum(float(np.sum(grad**2)) for grad in grads.values()))
                if not np.isfinite(norm) or not np.isfinite(loss):raise FloatingPointError("training diverged")
                clip=min(1.,5/max(norm,1e-12));step+=1
                for k,grad in grads.items():
                    grad*=clip
                    m[k]=.9*m[k]+.1*grad;v[k]=.999*v[k]+.001*grad**2
                    self.p[k]-=lr*(m[k]/(1-.9**step))/(np.sqrt(v[k]/(1-.999**step))+1e-8)
            ap=float(average_precision_score(y_val,self.predict_proba(x_val)))
            history.append({"epoch":epoch,"train_loss":float(np.mean(losses)),"validation_ap":ap})
            if ap>best+1e-6:
                best=ap;best_epoch=epoch;best_params={k:a.copy() for k,a in self.p.items()}
            if epoch-best_epoch>=patience:break
        self.p=best_params
        return {"best_epoch":best_epoch,"best_validation_ap":best,"history":history}
    def save(self,path):
        # Numeric tensor archive: no object arrays and no executable pickle.
        np.savez_compressed(path,**self.p)
    @classmethod
    def load(cls,path,*,n_volume,n_behavior,width=48,gated=True):
        model=cls(n_volume,n_behavior,width=width,gated=gated)
        with np.load(path,allow_pickle=False) as archive:
            if set(archive.files)!=set(model.p):raise ValueError("wrong parameter set")
            for k,old in model.p.items():
                a=archive[k]
                if a.shape!=old.shape or a.dtype!=np.float32 or not np.isfinite(a).all():
                    raise ValueError("invalid tensor")
                model.p[k]=a.copy()
        return model
