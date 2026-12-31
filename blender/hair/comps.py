import sys,json
import numpy as np
from heads import *
def comps(v,t,n=4):
    u,inv=np.unique(np.round(v,n),axis=0,return_inverse=True); inv=inv.reshape(-1); p=np.arange(len(u))
    def f(a):
        while p[a]!=a: p[a]=p[p[a]]; a=p[a]
        return a
    for a,b,c in inv[t]:
        a,b,c=f(a),f(b),f(c); p[b]=a; p[f(c)]=f(a)
    return np.array([f(i) for i in range(len(u))])[inv]
def parts(f):
    d=json.load(open(f'{K}/dump/{f}/parts.json'))
    for p in d['parts']:
        A=lambda s,z,p=p:np.fromfile(f"{K}/dump/{f}/{p['id']}_{s}.f32",'f4').reshape(-1,z)
        yield d,p,A
if __name__=='__main__':
    for d,p,A in parts(sys.argv[1]):
        if not p['node'].endswith(sys.argv[2]) or p['mat'][:4] in ('SKIN','HAIR'): continue
        v=A('POSITION',3);uv=A('TEXCOORD_0',2) if 'TEXCOORD_0' in p['attrs'] else np.zeros((len(v),2));t=np.fromfile(f"{K}/dump/{sys.argv[1]}/{p['id']}_I.u32",'u4').reshape(-1,3).astype(int);c=comps(v,t);col=A('COLOR_0',3 if len(np.fromfile(f"{K}/dump/{sys.argv[1]}/{p['id']}_COLOR_0.f32",'f4'))==3*len(v) else 4) if 'COLOR_0' in p['attrs'] else np.ones((len(v),3))
        for k in np.unique(c):
            i=c==k
            if v[i][:,1].min()<.8: continue
            print(p['node'],p['mat'],'v',i.sum(),'t',(c[t[:,0]]==k).sum(),'min',v[i].min(0).round(3),'max',v[i].max(0).round(3),'uv',uv[i].min(0).round(3),uv[i].max(0).round(3),'c',col[i].mean(0)[:3].round(2))
