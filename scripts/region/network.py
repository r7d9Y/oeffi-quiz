# 4. Thin out express connections, add railways and rivers, relax everything around the fixed Vienna map.
import os;ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))+'/'
# graph + geographic relaxation around the fixed Vienna plan -> net.json for the annealer
import pickle,math,sys,json,collections,heapq,time,re
import numpy as np
from scipy.spatial import Delaunay,cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import splu
from shapely.geometry import LineString,MultiLineString,Polygon,shape
from shapely.ops import linemerge,polygonize,unary_union
S=sys.argv[1];EXP=float(sys.argv[2]) if len(sys.argv)>2 else .45;WD=float(sys.argv[3]) if len(sys.argv)>3 else .1;SP=float(sys.argv[5]) if len(sys.argv)>5 else 40;OUT=sys.argv[4] if len(sys.argv)>4 else ''
R=ROOT+'src/data/';J=lambda f:json.load(open(R+f));d=pickle.load(open(S+'/prep.pkl','rb'));t0=time.time()
pos,E,same,sp,label,nm,city=(d[k] for k in('pos','E','same','sp','label','nm','city'))
KX=math.cos(math.radians(47.95))*111320;flat=lambda lo,la:(lo*KX,-la*110574)
o=J('networks/ostregion.json');vb=J('extensions/vienna-buses.json');vt=J('extensions/vienna-trams.json')
plan={**vt['map']['combinedMap']['positions'],**vb['map']['positions']}
nid={};geo=[];meta=[]
def node(k,p,m): nid[k]=len(geo);geo.append(p);meta.append(m)
for n in sorted(pos):
    if n not in same: node(('s',n),pos[n],dict(name=n))
for i in sorted(sp):
    if i in label: k=nid['s',label[i]];nid['r',i]=k;geo[k]=sp[i];meta[k]=dict(name=nm[i],rail=i,bus=label[i])
    else: node(('r',i),sp[i],dict(name=nm[i],rail=i))
N0=len(geo)
# --- bus edges
end=lambda n:('c',same[n]) if n in same else nid['s',n]
VG={}
for n in same: VG.setdefault(same[n],pos[n])
L=collections.Counter()
for (a,b),n in E.items():
    a,b=end(a),end(b)
    if (isinstance(a,tuple) and isinstance(b,tuple)) or a==b: continue
    L[tuple(sorted((a,b),key=str))]+=n
P=lambda x:VG[x[1]] if isinstance(x,tuple) else geo[x]
length={e:math.dist(P(e[0]),P(e[1])) for e in L};adj=collections.defaultdict(dict)
for (a,b),l in length.items(): adj[a][b]=l;adj[b][a]=l
cityn=[x for x in adj if isinstance(x,tuple)]
def around(a,b,limit):
    q=[(0,0,a)];D={a:0};c=0
    while q:
        x,_,u=heapq.heappop(q)
        if u==b: return x
        if x>D[u]: continue
        it=list(adj[u].items())
        if isinstance(u,tuple): it+=[(w,math.dist(P(u),P(w))*1.2) for w in cityn if w!=u]
        for w,l in it:
            if {u,w}=={a,b} and w in adj[u]: continue
            y=x+l
            if y<=limit and y<D.get(w,1e18): D[w]=y;c+=1;heapq.heappush(q,(y,c,w))
    return None
drop=0;out=lambda x:isinstance(x,tuple) or len(adj[x])>1
for e in sorted(length,key=lambda e:(-length[e],str(e))):
    l=length[e];a,b=e;touch=isinstance(a,tuple) or isinstance(b,tuple)
    lim=l*1.25+60 if l<1500 else l*1.6 if l<4000 else l*3+4000
    if out(a) and out(b) and ((touch and l>3500 and around(a,b,1e9) is not None) or (l>12000 and around(a,b,1e9) is not None) or around(a,b,lim) is not None): del adj[a][b];del adj[b][a];drop+=1
edges=sorted([(a,b) for a in adj for b in adj[a] if str(a)<str(b)],key=str);nb=len(edges)
l=sorted(((round(math.dist(P(a),P(b))),*(meta[x]['name'] if not isinstance(x,tuple) else 'W '+city[x[1]] for x in(a,b))) for a,b in edges),reverse=True);print('Buskanten',len(L),'→',nb,'längste',l[:14])
# --- rail edges
rr={r['id']:r['name'] for r in o['routes'] if r['mode']=='rail'};X=collections.defaultdict(set)
for s in o['map']['segments']:
    if isinstance(s,dict) and s.get('stopIds') and set(s['routeIds'])&set(rr):
        a,b=s['stopIds']
        if a in sp or b in sp: X[tuple(sorted((a,b)))]|={rr[r] for r in s['routeIds'] if r in rr}
allv=pickle.load(open(S+'/all.pkl','rb'))['stops'];evu=pickle.load(open(S+'/evu.pkl','rb'))['stops']
key=lambda s:re.sub(r'[^a-zäöüß0-9]','',re.sub(r'straße|str\.','str',re.sub(r'gasse|g\.','g',re.sub('^wien ','',s.lower()))).replace('bahnhof','').replace('bhf','').replace('hbf','hauptbahnhof'))
wl=collections.defaultdict(list)
for n,lo,la in allv.values():
    if n.startswith('Wien '): wl[key(n)].append(flat(lo,la))
for n,la,lo in evu.values():
    if n.startswith('Wien '): wl[key(n)].append(flat(lo,la))
for i,n in city.items():
    if i not in VG and key(n) in wl: VG[i]=tuple(np.mean(wl[key(n)],0))
for i,n in city.items():
    if n=='Kledering': VG[i]=flat(16.4386,48.1335)
rail=[]
for (a,b),names in sorted(X.items()):
    u,w=(nid['r',i] if i in sp else ('c',i) for i in(a,b)); rail.append((u,w,sorted(names)))
    for x in(u,w):
        if isinstance(x,tuple) and x[1] not in VG: print('Stadtstation ohne Lage',city[x[1]])
print('Bahnkanten',len(rail),'Wien mit Lage',len(VG),'von',len(city))
# --- water
ways=collections.defaultdict(list)
for e in json.load(open(S+'/region-water.json'))['elements']:
    if e['type']=='way':
        n=e['tags']['name'];k='donau' if re.search('Donau|Dunaj',n) else 'march' if re.search('March|Morava',n) else 'thaya'
        ways[k].append(LineString([flat(p['lon'],p['lat']) for p in e['geometry']]))
    else: see=max(polygonize(unary_union([LineString([flat(p['lon'],p['lat']) for p in m['geometry']]) for m in e['members'] if m['role']=='outer'])),key=lambda p:p.area)
def river(k):
    m=linemerge(ways[k]);m=max(m.geoms,key=lambda g:g.length) if m.geom_type!='LineString' else m;c=np.array(m.simplify(250).coords);return c if c[0][0]<c[-1][0] else c[::-1]
don,mar,tha=(river(k) for k in('donau','march','thaya'));full={k:LineString(v) for k,v in(('donau',don),('march',mar),('thaya',tha))}
print({k:(round(v.length/1000),[round(x/KX,2) for x in(v.coords[0][0],v.coords[-1][0])],[round(-y/110574,2) for y in(v.coords[0][1],v.coords[-1][1])]) for k,v in full.items()},'See',round(see.area/1e6))
def sample(line,step=2200): n=max(2,round(line.length/step)+1);return [line.interpolate(t,normalized=True).coords[0] for t in np.linspace(0,1,n)]
def part(line,lo,hi): # by longitude
    c=[p for p in line.coords if lo<=p[0]/KX<=hi];return LineString(c)
chains=[('donau-west',sample(part(full['donau'],14.4,16.335)),'n'),('donau-ost',sample(part(full['donau'],16.55,17.25)),'s')]
chains.append(('march',sample(full['march']),None)) if False else None
W=[];C=[]
def chain(name,pts,first=None,last=None):
    ids=[]
    for p in pts: ids.append(len(geo));geo.append(p);meta.append(dict(water=name))
    C.append((name,ids,first,last))
chain('donau-west',chains[0][1]);chain('donau-ost',chains[1][1])
mp=[p for p in full['march'].coords if -p[1]/110574<48.8];chain('march',sample(LineString(mp)))
tp=part(full['thaya'],16.15,17.3);chain('thaya',sample(tp))
ring=sample(LineString(see.simplify(600).exterior.coords),4200)[:-1];chain('see',ring)
N=len(geo);print('Knoten',N0,'+ Wasser',N-N0)
# --- relaxation
ids=list(VG);V=np.array([VG[i] for i in ids]);PV=np.array([(plan[i]['x'],plan[i]['y']) for i in ids])
# fixed river ends of the plan
anchors=[(flat(16.345,48.29),(915,-10)),(flat(16.52,48.155),(2345,1427))]
V=np.r_[V,[a for a,_ in anchors]];PV=np.r_[PV,[b for _,b in anchors]]
A=np.r_[np.array(geo),V];ci={i:N+k for k,i in enumerate(ids)};ix=lambda x:ci[x[1]] if isinstance(x,tuple) else x
wat=[]
for name,c,_,_ in C:
    wat+=[(a,b) for a,b in zip(c,c[1:])]
    if name=='see': wat.append((c[-1],c[0]))
wat.append((C[0][1][-1],N+len(ids)));wat.append((C[1][1][0],N+len(ids)+1))
Eb=np.array([(ix(a),ix(b)) for a,b in edges]);Er=np.array([(ix(a),ix(b)) for a,b,_ in rail]);Ew=np.array(wat)
T=Delaunay(A+np.random.default_rng(1).normal(0,.5,A.shape)).simplices
D=np.unique(np.sort(np.r_[T[:,[0,1]],T[:,[1,2]],T[:,[0,2]]],1),axis=0);D=D[(D<N).any(1)];D=D[np.hypot(*(A[D[:,0]]-A[D[:,1]]).T)<25000]
rows=np.r_[Eb,Er,Ew,D];vec=A[rows[:,1]]-A[rows[:,0]];l=np.maximum(np.hypot(*vec.T),1);want=SP*1.15*np.clip(l/600,.8,30)**EXP
nD=len(rows)-len(D)
w=np.r_[np.where(l[:nb]<4000,1,.1),np.full(len(Er),.12),np.full(len(Ew),.3),np.full(len(D),WD)*np.minimum(1,900/l[nD:])]
base=np.r_[np.zeros((N,2)),PV]
def solve(w):
    tgt=vec/l[:,None]*want[:,None];a,b=rows.T;fa,fb=a>=N,b>=N;f=~fa&~fb
    M=coo_matrix((np.r_[w[~fa],w[~fb],-w[f],-w[f],np.full(N,1e-7)],(np.r_[a[~fa],b[~fb],a[f],b[f],range(N)],np.r_[a[~fa],b[~fb],b[f],a[f],range(N)])),shape=(N,N)).tocsc();rhs=np.zeros((N,2))
    for s,i,j,fi,fj in((-1,a,b,fa,fb),(1,b,a,fb,fa)):
        k=~fi;np.add.at(rhs,i[k],(w[:,None]*tgt)[k]*s);k=~fi&fj;np.add.at(rhs,i[k],w[k,None]*base[j[k]])
    return splu(M).solve(rhs)
cr=lambda u,v:u[:,0]*v[:,1]-u[:,1]*v[:,0];area=lambda X,T:cr(X[T[:,1]]-X[T[:,0]],X[T[:,2]]-X[T[:,0]]);s0=np.sign(area(A,T));ot=(T<N).any(1)
best=None
for it in range(16):
    q=solve(w);X_=np.r_[q,PV];fl=(np.sign(area(X_,T))!=s0)&ot;bad=np.zeros(len(A),bool);bad[np.unique(T[fl])]=True;w[nD:]*=np.where(bad[D].any(1),1.6,1)
    score=fl.sum()
    if best is None or score<best[0]: best=(score,q,it)
    if it in(0,6,15): print(it,'umgeklappt',fl.sum(),'von',ot.sum(),'NN',np.percentile(cKDTree(q[:N0]).query(q[:N0],k=2)[0][:,1],[5,25,50,75]).round(1),X_.min(0).round(),X_.max(0).round())
_,q,it=best;X_=np.r_[q,PV];print('genommen',it,best[0]);
json.dump(dict(n=N0,q=q.tolist(),geo=A[:N].tolist(),meta=meta,city=ids,cityGeo=V.tolist(),cityPos=PV.tolist(),bus=Eb.tolist(),count=[L[e] for e in edges],rail=[[int(a),int(b),n] for (a,b),(_,_,n) in zip(Er.tolist(),rail)],water=[(n,c) for n,c,_,_ in C]),open(S+f'/net{OUT}.json','w'))
