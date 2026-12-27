# 5. Pull dense towns apart, smooth the rivers, write the input of layout.cpp.
import os;ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))+'/'
# pull dense towns apart (PRISM), smooth and freeze the rivers, write the input of the annealer
import json,math,sys,collections,time
import numpy as np
from scipy.spatial import Delaunay,cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import splu
from shapely.geometry import LineString
from shapely import STRtree
import re
S=sys.argv[1];n=json.load(open(S+'/'+sys.argv[2]));DM=float(sys.argv[3]) if len(sys.argv)>3 else 32;t0=time.time()
N0=n['n'];q=np.array(n['q']);N=len(q);PV=np.array(n['cityPos']);X=np.r_[q,PV];bus=np.array(n['bus']);rail=np.array([r[:2] for r in n['rail']]);G=np.r_[np.array(n['geo']),np.array(n['cityGeo'])]
Ew=[];
for name,c in n['water']: Ew+=list(zip(c,c[1:]))+([(c[-1],c[0])] if name=='see' else [])
Ew=np.array(Ew);net=np.r_[bus,rail,Ew]
R=np.full(len(X),1.0);iswat=np.zeros(len(X),bool);iswat[N0:N]=True
def step(X,dm):
    T=Delaunay(X+np.random.default_rng(2).normal(0,.01,X.shape)).simplices
    D=np.unique(np.sort(np.r_[T[:,[0,1]],T[:,[1,2]],T[:,[0,2]]],1),axis=0);D=D[(D<N).any(1)]
    r=np.r_[D,net[(net<N).any(1)]];v=X[r[:,1]]-X[r[:,0]];l=np.maximum(np.hypot(*v.T),1e-3)
    need=np.where(iswat[r].any(1),np.where(iswat[r].all(1),0,dm*.8),dm);f=np.maximum(need/l,1);f=np.minimum(f,1.5);w=1/(l*f)**2*np.where(f>1,3,1);tgt=v*f[:,None]
    a,b=r.T;fa,fb=a>=N,b>=N;k=~fa&~fb
    M=coo_matrix((np.r_[w[~fa],w[~fb],-w[k],-w[k],np.full(N,1e-9)],(np.r_[a[~fa],b[~fb],a[k],b[k],range(N)],np.r_[a[~fa],b[~fb],b[k],a[k],range(N)])),shape=(N,N)).tocsc();rhs=np.zeros((N,2))
    for s,i,j,fi,fj in((-1,a,b,fa,fb),(1,b,a,fb,fa)):
        m=~fi;np.add.at(rhs,i[m],(w[:,None]*tgt)[m]*s);m=~fi&fj;np.add.at(rhs,i[m],w[m,None]*X[j[m]])
    return np.r_[splu(M).solve(rhs),X[N:]],(f>1.02).sum()
for it in range(36):
    X,c=step(X,DM*min(1,.4+it*.03))
    if it%12==11: print(it,'zu nah',c,'NN',np.percentile(cKDTree(X[:N0]).query(X[:N0],k=2)[0][:,1],[1,5,25,50]).round(1),X.min(0).round(),X.max(0).round())
# rivers: octilinear polylines through simplified points
def octi(P):
    P=[(round(x/6)*6,round(y/6)*6) for x,y in P];o=[P[0]]
    for (ax,ay),(bx,by) in zip(P,P[1:]):
        dx,dy=bx-ax,by-ay;m=min(abs(dx),abs(dy));sx,sy=np.sign(dx)*m,np.sign(dy)*m
        d1=(ax+sx,ay+sy);d2=(bx-sx,by-sy) # diagonal first / last
        if len(o)>1:
            px,py=o[-1][0]-o[-2][0],o[-1][1]-o[-2][1];an=lambda c:-(px*(c[0]-ax)+py*(c[1]-ay))/(math.hypot(px,py)*math.hypot(c[0]-ax,c[1]-ay)+1e-9) if c!=(ax,ay) else 1
            c=min((d1,d2),key=an)
        else: c=d1
        for p in(c,(bx,by)):
            if p!=o[-1]: o.append(p)
    return o
water={}
for name,c in n['water']:
    P=[tuple(X[i]) for i in c]
    if name=='see': P=P+[P[0]]
    if name=='donau-west': P.append((915,-10))
    if name=='donau-ost': P=[(2345,1427)]+P
    s=LineString(P);w=np.array(s.simplify(60 if name!='see' else 45).coords);water[name]=octi(w)
print({k:len(v) for k,v in water.items()})
# rail: start at the exits of the Vienna plan, bend points on long stretches
EXIT={('Vösendorf-Siebenhirten',):((904.11,1642.44),(0,1)),('Liesing',):((415.4,1639.8),(0,1)),('Süßenbrunn',):((2201.4,31.5),(.966,-.259)),('Gerasdorf',):((2064.9,31.5),(.5,-.866)),('Strebersdorf',):((1164,31.6),(-.707,-.707)),('Nußdorf',):((882.4,31.6),(-.707,-.707)),('Weidlingau','Hütteldorf'):((32.2,787.1),(-.707,-.707)),('Kledering',):((1774.8,1639.4),(.707,.707)),('Blumental',):((1359.9,1639.1),(.499,.867)),('Schwechat',):((2039.7,1583.5),(.707,.707))}
RD=ROOT+'src/data/';o_=json.load(open(RD+'networks/ostregion.json'));cn={a['id']:a['name'] for a in o_['stops']}
ex={};bendX=[];bendG=[];newrail=[];chains=[];exitdir={};exX=[];exG=[]
for ri,(a,b) in enumerate(rail.tolist()):
    if a>=N: a,b=b,a
    e=b
    if b>=N and b-N<len(n['city']):
        nmc=cn[n['city'][b-N]];hit=[v for k,v in EXIT.items() if nmc in k]
        if hit:
            if hit[0] not in ex: ex[hit[0]]=len(exX);exX.append(hit[0][0]);exG.append(G[b])
            e=('e',ex[hit[0]]);exitdir[ri]=hit[0][1]
        else: print('Bahn ab Station',nmc)
    pa,pb=X[a],np.array(exX[e[1]]) if isinstance(e,tuple) else X[b]
    k=max(0,round(math.dist(pa,pb)/70)-1);c=[a]
    for j in range(k):
        t=(j+1)/(k+1);c.append(('b',len(bendX)));bendX.append(pa*(1-t)+pb*t);bendG.append(G[a]*(1-t)+G[b]*t)
    c.append(e);chains.append(c)
nb_,nc_=len(bendX),len(n['city'])
# new numbering: stops, bends | city, exits
code=lambda i:N0+i[1] if isinstance(i,tuple) and i[0]=='b' else N0+nb_+nc_+i[1] if isinstance(i,tuple) else i if i<N0 else N0+nb_+i-N
Z=np.r_[X[:N0],np.array(bendX),X[N:N+nc_],np.array(exX)];GZ=np.r_[G[:N0],np.array(bendG),G[N:N+nc_],np.array(exG)]
bus=np.array([[code(int(a)),code(int(b))] for a,b in bus]);sub=[];owner=[];first={}
for ri,c in enumerate(chains):
    for p,q_ in zip(c,c[1:]): sub.append((code(p),code(q_)));owner.append(ri)
    if ri in exitdir: first[len(sub)-1]=exitdir[ri]
rail=np.array(sub);NF=N0+nb_;print('Knickpunkte',nb_,'Ausfahrten',len(exX))
_sp=dict(rail=[[code(p) for p in c] for c in chains],free=NF,X=Z.tolist(),water={k:[list(map(float,p)) for p in v] for k,v in water.items()})
# --- real crossings
G=GZ
geoL=lambda e:LineString([G[e[0]],G[e[1]]])
allE=np.r_[bus,rail];lines=[geoL(e) for e in allE];tr=STRtree(lines);pairs=[]
a,b=tr.query(lines,predicate='crosses');pairs=[(int(i),int(j)) for i,j in zip(a,b) if i<j]
G=GZ
exec(open(os.path.dirname(os.path.abspath(__file__))+'/water.py').read())
# every stop starts on its real bank of the Danube
from shapely.geometry import Polygon,Point
from shapely.prepared import prep as _prep
def north(c): c=list(c);c=c if c[0][0]<c[-1][0] else c[::-1];return Polygon([(c[0][0]-1e6,c[0][1]),*c,(c[-1][0]+1e6,c[-1][1]),(c[-1][0]+1e6,-1e8),(c[0][0]-1e6,-1e8)]).buffer(0)
RN=north(real['donau'].simplify(30).coords);dl=water['donau-west']+water['donau-ost'];MN=north(dl);dline=LineString(dl);moved=0
rn=_prep(RN);mn=_prep(MN)
for i in range(NF):
    q_=Point(Z[i]);w_=dline.distance(q_)
    if w_>420: continue
    side_=rn.contains(Point(GZ[i]))
    if side_!=mn.contains(q_) or w_<17:
        s_=dline.project(q_);p0=np.array(dline.interpolate(s_).coords[0]);t0_=np.array(dline.interpolate(max(0,s_-4)).coords[0]);t1_=np.array(dline.interpolate(s_+4).coords[0]);t_=(t1_-t0_)/np.hypot(*(t1_-t0_))
        nrm=np.array([t_[1],-t_[0]]);sg_=1 if side_ else -1;off=24+min(w_,60)*.3+(i*7%5)*3
        for f_ in(1,1.6,2.4,.8):
            z_=p0+nrm*sg_*off*f_
            if mn.contains(Point(z_))==side_ and dline.distance(Point(z_))>16: break
        Z[i]=z_;moved+=1
print('ans richtige Ufer gesetzt',moved)
need=[[len(getattr(x:=l.intersection(real[k]),'geoms',[x] if not x.is_empty else []))%2 for k in('donau','march','see')] for l in lines]
print('echte Kreuzungen',len(pairs),'Donau',sum(x[0] for x in need),'March',sum(x[1] for x in need),'See',sum(x[2] for x in need))
# --- turns: which edges continue each other
at=collections.defaultdict(list)
for i,(u,v) in enumerate(allE): at[u].append((i,v));at[v].append((i,u))
turns=[]
for v,l in at.items():
    if v>=NF: continue
    for kind in(0,1):
        k=[(i,o,math.atan2(*(G[o]-G[v])[::-1])) for i,o in l if (i>=len(bus))==bool(kind)]
        c=sorted((abs(math.pi-abs(math.remainder(x[2]-y[2],2*math.pi))),x[0],y[0]) for p,x in enumerate(k) for y in k[:p]);used=set()
        for d,i,j in c:
            if i in used or j in used or (len(k)>2 and d>1.2): continue
            used|={i,j};turns.append((v,i,j,(2.6 if kind else 1.8) if len(k)==2 else (2 if kind else 1.1)))
# --- city obstacles
RD=ROOT+'src/data/';vb=json.load(open(RD+'extensions/vienna-buses.json'));cs=[]
def segs(path):
    o=[];c=None
    for op,a in re.findall(r'([ML])\s*([-\d. ,]+)',path):
        v=list(map(float,re.findall(r'-?[\d.]+',a)))
        for i in range(0,len(v),2):
            p=(v[i],v[i+1])
            if op=='M' and i==0: c=p;continue
            o.append((c,p));c=p
    return o
vt=json.load(open(RD+'extensions/vienna-trams.json'))['map']['combinedMap'];cityset=set(n['city'])
for s in vb['map']['segments']+[s for s in vt['segments'] if s.get('layer') not in(10,18)]:
    if s.get('stopIds') and not any(i in cityset for i in s['stopIds']): continue
    for a,b in segs(s['path']):
        if a!=b and max(a[1],b[1])<1700: cs.append((*a,*b,s['width']/2))
print('Hindernisse Wien',len(cs))
real_l=np.maximum(np.hypot(*(G[allE[:,1]]-G[allE[:,0]]).T),1);dirs=(G[allE[:,1]]-G[allE[:,0]])/real_l[:,None]
want=np.where(np.arange(len(allE))<len(bus),36*np.clip(real_l/600,.9,8)**.25,45)
for k,v in first.items(): dirs[len(bus)+k]=(-v[0],-v[1]);want[len(bus)+k]=46
meta=n['meta'];rid={'donau-west':0,'donau-ost':0,'march':1,'see':2,'thaya':3}
with open(S+'/anneal.in','w') as f:
    f.write(f'{len(Z)} {NF} {len(allE)} {len(bus)} {len(turns)} {len(pairs)} {len(cs)} {sum(len(w)-1 for w in water.values())}\n')
    for i,p in enumerate(Z): f.write(f'{p[0]} {p[1]} {(5.2 if "rail" in meta[i] else 3) if i<N0 else 1 if i<NF else 2.3 if i<NF+nc_ else 1}\n')
    for i,(a,b) in enumerate(allE): f.write(f'{a} {b} {dirs[i][0]} {dirs[i][1]} {want[i]} {need[i][0]} {need[i][1]} {need[i][2]}\n')
    for t in turns: f.write('%d %d %d %g\n'%t)
    for p in pairs: f.write('%d %d\n'%p)
    for c_ in cs: f.write('%g %g %g %g %g\n'%c_)
    for k,w in water.items():
        for a,b in zip(w,w[1:]): f.write(f'{a[0]+.37} {a[1]+.21} {b[0]+.37} {b[1]+.21} {rid[k]}\n') # off the grid: no stop lies exactly on it
print(round(time.time()-t0),'s')
_sp['X']=Z.tolist();json.dump(_sp,open(S+'/spread.json','w'))
