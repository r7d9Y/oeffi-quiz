# 2. Follow every bus line along its real way and connect all stops it passes.
import os;ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))+'/'
GTFS=os.environ.get('VOR_GTFS',ROOT+'20261224-0109_gtfs_vor_2027.zip')
import pickle,collections,math,sys,zipfile,re,json,time,heapq,os
import numpy as np
from multiprocessing import Pool
from scipy.spatial import cKDTree
S=sys.argv[1];d=pickle.load(open(S+'/all.pkl','rb'));stops=d['stops'];pat=d['pat'];routes=d['routes']
K=math.cos(math.radians(47.95))*111320;xy=lambda lo,la:(lo*K,la*110574)
used=sorted({s for k in pat for s in k[1]});idx={s:i for i,s in enumerate(used)}
P=np.array([xy(*stops[s][1:]) for s in used]);names=[stops[s][0] for s in used]
tree=cKDTree(P)
t0=time.time()
want={v[1] for v in pat.values()};raw=collections.defaultdict(list)
with zipfile.ZipFile(GTFS).open('shapes.txt') as h:
    h.readline()
    for l in h:
        p=l.split(b'","');i=p[0][1:].decode()
        if i in want: raw[i].append((int(p[3]),float(p[2]),float(p[1])))
print('shapes',len(raw),round(time.time()-t0),'s',flush=True)
shape={i:np.array([xy(x,y) for _,x,y in sorted(v)]) for i,v in raw.items()}
def one(item):
    (rid,seq),(n,sid)=item;L=shape.get(sid);ids=[idx[s] for s in seq];out=[]
    if L is None or len(L)<2: return [(a,b,None) for a,b in zip(ids,ids[1:])],0
    keep=np.r_[True,np.hypot(*(L[1:]-L[:-1]).T)>.01];L=L[keep]
    A=L[:-1];D=L[1:]-A;ln=np.hypot(D[:,0],D[:,1]);cum=np.r_[0,np.cumsum(ln)]
    def proj(p,lo):
        t=np.clip(((p-A)*D).sum(1)/ln**2,0,1);q=A+D*t[:,None];dist=np.hypot(*(q-p).T);pos=cum[:-1]+t*ln
        ok=pos>=lo-30; 
        if not ok.any(): return None,None
        near=dist[ok].min();c=np.where(ok&(dist<near+8))[0][0];return pos[c],dist[c]
    # intermediate platforms close to the drawn way
    m=int(cum[-1]//15)+1;s=np.linspace(0,cum[-1],m+1);pts=np.c_[np.interp(s,cum,L[:,0]),np.interp(s,cum,L[:,1])]
    cand=sorted(set(np.concatenate([np.array(x,int) for x in tree.query_ball_point(pts,26)] or [np.array([],int)])))if len(pts) else []
    pos=[];lo=0;bad=0
    for i in ids:
        q,dd=proj(P[i],lo)
        if q is None or dd>300: bad+=1;q=lo
        pos.append(q);lo=q
    passing=[]
    for c in cand:
        t=np.clip(((P[c]-A)*D).sum(1)/ln**2,0,1);q=A+D*t[:,None];dist=np.hypot(*(q-P[c]).T);po=cum[:-1]+t*ln
        last=-1e9
        for k in np.where(dist<18)[0]:
            if po[k]-last>150: passing.append((po[k],c));last=po[k]
    passing.sort()
    for (a,pa),(b,pb) in zip(zip(ids,pos),zip(ids[1:],pos[1:])):
        mid=[c for q,c in passing if pa+20<q<pb-20 and names[c]!=names[a] and names[c]!=names[b]]
        way=[a]+mid+[b];ln2=pb-pa
        out+= [(u,w,ln2/(len(way)-1)) for u,w in zip(way,way[1:])]
    return out,bad
if __name__=='__main__':
    with Pool(10) as pool: res=pool.map(one,list(pat.items()),chunksize=40)
    E=collections.Counter();bad=0
    for (k,(n,_)),(o,b) in zip(pat.items(),res):
        bad+=b
        for a,c,_ in o:
            u,w=sorted((names[a],names[c]))
            if u!=w: E[u,w]+=n
    pickle.dump(dict(E=E,P=P,names=names,used=used),open(S+'/graph.pkl','wb'))
    print('edges',len(E),'far from way',bad,round(time.time()-t0),'s')
    at=collections.defaultdict(list)
    for i,n in enumerate(names): at[n].append(P[i])
    sp={n:max(math.dist(a,b) for a in p for b in p) for n,p in at.items()}
    print('spread>600',sorted(((round(v),n) for n,v in sp.items() if v>600),reverse=True)[:40],sum(v>600 for v in sp.values()))
