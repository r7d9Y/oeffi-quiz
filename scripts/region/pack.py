# 7. Final geometry and data file for the app.
import os;ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))+'/'
# final geometry: octilinear paths, tiles, data pack
import json,math,sys,collections,re,pickle
import numpy as np
S=sys.argv[1];OUT=sys.argv[2];sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
n=json.load(open(S+'/netb.json'));sp=json.load(open(S+'/'+sys.argv[4]));P=np.loadtxt(S+'/'+sys.argv[3]);h=open(S+'/'+sys.argv[5]);N,F,E,B,*_=map(int,h.readline().split())
R=[float(h.readline().split()[2]) for _ in range(N)];ed=[list(map(int,h.readline().split()[:2])) for _ in range(E)]
N0=n['n'];meta=n['meta'];P=np.round(P,1);d=pickle.load(open(S+'/prep.pkl','rb'));A=pickle.load(open(S+'/all.pkl','rb'))
C=60;grid=collections.defaultdict(list)
real=[i for i in range(N) if i<N0 or (i>=F and R[i]>1)]
for i in real: grid[int(P[i][0]//C),int(P[i][1]//C)].append(i)
def segd(p,a,b):
    u=b-a;t=np.clip(((p-a)@u)/max(u@u,1e-9),0,1);return math.hypot(*(p-a-t*u))
def bad(path,skip,hw):
    c=0;
    for a,b in zip(path,path[1:]):
        a,b=np.array(a),np.array(b)
        for i in range(int(min(a[0],b[0])//C)-1,int(max(a[0],b[0])//C)+2):
            for j in range(int(min(a[1],b[1])//C)-1,int(max(a[1],b[1])//C)+2):
                for v in grid.get((i,j),()):
                    if v not in skip:
                        k=segd(P[v],a,b)-R[v]-hw
                        if k<4: c+=1+(4-k)
    return c
def octi(a,b,skip,hw):
    dx,dy=b[0]-a[0],b[1]-a[1];ax,ay=abs(dx),abs(dy);m=min(ax,ay)
    if min(ax,ay,abs(ax-ay))<.15: return [a,b],0
    sx,sy=math.copysign(1,dx),math.copysign(1,dy);o=[]
    for f in(0,1,.5,.25,.75): # diagonal at the end, at the start, in the middle
        L=max(ax,ay)-m;h_=(lambda t:(sx*t,0) if ax>ay else (0,sy*t));q=[a];u=h_(L*(1-f))
        p1=(a[0]+u[0],a[1]+u[1]);p2=(p1[0]+sx*m,p1[1]+sy*m);path=[a]
        for p in(p1,p2,b):
            if math.dist(p,path[-1])>.2: path.append(tuple(round(c,1) for c in p))
        o.append((bad(path,skip,hw)*10+len(path)+(f not in(0,1)),path))
    k=min(o,key=lambda x:x[0]);return k[1],k[0]>=10
wat=[dict(path='M'+'L'.join('%g %g'%tuple(p) for p in w),width=25.6 if 'donau' in k else 13,**({'area':True} if k=='see' else {})) for k,w in sp['water'].items() if 'donau' not in k]
west,ost=sp['water']['donau-west'],sp['water']['donau-ost'] # in the city the river lies on x - y = 900
print(west[-3:],ost[:4]);don=west[:-1]+[[west[-2][0],west[-2][0]-900]]+[[ost[2][1]+900,ost[2][1]]]+ost[2:];wat.append(dict(path='M'+'L'.join('%g %g'%tuple(p) for p in don),width=25.6))
wat.append(dict(path='M868 -32L906 -32L2108.7 1170.8',width=10.2))
from tidy import tidy
from shapely.geometry import LineString,MultiLineString,Point
from shapely.affinity import translate
rv={'donau':translate(MultiLineString([sp['water']['donau-west'],sp['water']['donau-ost']]),.37,.21)}
hh=open(S+'/'+sys.argv[5]);hh.readline();[hh.readline() for _ in range(N)];need=[int(hh.readline().split()[5]) for _ in range(E)]
wl=[(LineString([tuple(map(float,p.replace(',',' ').split())) for p in x['path'][1:].split('L')]),x['width']/2) for x in wat]
def simple(a,b):
    p,_=octi(a,b,(),1);return p
import types
def fast(a,b): # same choice as octi without looking at other stops
    dx,dy=b[0]-a[0],b[1]-a[1];ax,ay=abs(dx),abs(dy);m=min(ax,ay)
    if min(ax,ay,abs(ax-ay))<.15: return [a,b]
    sx,sy=math.copysign(m,dx),math.copysign(m,dy);p=(round(b[0]-sx,1),round(b[1]-sy,1));return [a,p,b]
tidy(P,R,ed,B,need,F,real,wl,fast,rv['donau'],[x for x in wl if x[1]>12][0])
# room for the dotted line from Gmünd towards the Czech border
for i in range(N0):
    if meta[i].get('name')=='Gmünd Lagerstraße': P[i]+=(6,6)
P=np.round(P,1);grid.clear()
for i in real: grid[int(P[i][0]//C),int(P[i][1]//C)].append(i)
T=lambda i:(float(P[i][0]),float(P[i][1]))
tiles=collections.defaultdict(list);conf=0;skew=0;paths=[]
for a,b in ed[:B]:
    p,c=octi(T(a),T(b),{a,b},1);conf+=c;skew+=len(p)>2;x,y=(p[0][0]+p[-1][0])/2,(p[0][1]+p[-1][1])/2;tiles[int(x//900),int(y//900)].append(p);paths.append(p)
print('Strecken mit Knick',skew,'davon an fremder Haltestelle',conf)
def join(ps):
    o=[]
    for p in ps:
        for q in p:
            while len(o)>1 and abs((o[-1][0]-o[-2][0])*(q[1]-o[-1][1])-(o[-1][1]-o[-2][1])*(q[0]-o[-1][0]))<.5 and (o[-1][0]-o[-2][0])*(q[0]-o[-1][0])+(o[-1][1]-o[-2][1])*(q[1]-o[-1][1])>=0: o.pop()
            if not o or q!=o[-1]: o.append(q)
    return o
f=lambda v:('%.1f'%v).rstrip('0').rstrip('.');D=lambda p:'M'+'L'.join(f(x)+' '+f(y) for x,y in p)
rail=[];rc=0
o_=json.load(open(ROOT+'src/data/networks/ostregion.json'));rn=collections.defaultdict(list)
for r in o_['routes']:
    if r['mode']=='rail': rn[r['name']].append(r)
for c,(a,b,names) in zip(sp['rail'],n['rail']):
    seg=[]
    for x,y in zip(c,c[1:]): p,k=octi(T(x),T(y),{x,y,c[0],c[-1]},3);rc+=k;seg.append(p)
    ends={meta[i]['rail'] if i<N0 else n['city'][i-n['cityStart']] if 'cityStart' in n else None for i in(c[0],)}
    s0=meta[c[0]]['rail'];ids=sorted({r['id'] for q in names for r in rn[q] if len(rn[q])==1 or s0 in r['stopIds']})
    rail.append(dict(path=D(join(seg)),routes=ids))
for r in o_['routes']: # lines drawn together with others: name them at their stations
    if r['mode']=='rail' and any(i in d['sp'] for i in r['stopIds']) and not any(r['id'] in x['routes'] for x in rail):
        for x,c in zip(rail,sp['rail']):
            if meta[c[0]]['rail'] in r['stopIds']: x['routes']=sorted(x['routes']+[r['id']])
from shapely.geometry import LineString,Point
def nameof(i): return meta[i]['name'] if i<N0 else 'W:'+n['city'][i-F] if i>=F and i-F<len(n['city']) else '·'
from shapely.affinity import translate
from shapely.geometry import MultiLineString
rv={'donau':translate(MultiLineString([sp['water']['donau-west'],sp['water']['donau-ost']]),.37,.21)}
hh=open(S+'/'+sys.argv[5]);hh.readline();[hh.readline() for _ in range(N)];need=[int(hh.readline().split()[5]) for _ in range(E)]
for (a,b),k in zip(ed,need):
    g=LineString([P[a],P[b]]).intersection(rv['donau']);c=len(getattr(g,'geoms',[g])) if not g.is_empty else 0
    if c!=k: print('Ufer',k,c,nameof(a),'–',nameof(b),P[a],P[b])
for (a,b),q in zip(ed[:B],paths):
    if bad(q,{a,b},1)>=1: print('berührt',nameof(a),'–',nameof(b),P[a])
for c,r in zip(sp['rail'],rail):
    q=[tuple(map(float,x.split())) for x in r['path'][1:].split('L')]
    if bad(q,{c[0],c[-1]},3)>=1: print('Bahn berührt',nameof(c[0]),'–',nameof(c[-1]))
dw=LineString(sp['water']['donau-west']).buffer(13);do=LineString(sp['water']['donau-ost']).buffer(13);from shapely.geometry import Polygon;se=Polygon(sp['water']['see'])
print('im Wasser',[nameof(i) for i in range(N0) if any(g.distance(Point(P[i]))<R[i] for g in(dw,do,se))])
print('Bahnstrecken',len(rail),'an fremder Haltestelle',rc)
# --- stops and lines
st=[];known={};idx={}
for i in range(N0):
    if 'rail' in meta[i]: known[meta[i]['rail']]=T(i)
    else: idx[meta[i]['name']]=len(st);st.append([meta[i]['name'],*T(i)])
K=list(known);K+=sorted(set(d['same'].values()));ki={k:len(st)+j for j,k in enumerate(K)};short={v:k for k,v in d['label'].items()}
fl={v:k for k,v in d['full'].items()} if False else d['full'] # short name -> full name?
raw2full={}
for k,v in d['full'].items(): raw2full[k]=v;raw2full[v]=raw2full.get(v,v)
def ref(name):
    if name in d['same']: return ki[d['same'][name]]
    if name in short: return ki[short[name]]
    return idx[name]
inv={}
for full_,rawn in ((v,k) for k,v in d['full'].items()): inv[full_]=rawn
lines=collections.defaultdict(dict)
names=json.load(open(S+'/fullnames.json'))
for (rid,seq),_ in A['pat'].items():
    for s in seq: lines[rid].setdefault(ref(names[A['stops'][s][0]]),1)
routes=sorted(([A['routes'][r][0] or A['routes'][r][1],list(v)] for r,v in lines.items()),key=lambda r:(r[0],len(r[1])))
served={i for _,v in routes for i in v};print('Haltestellen',len(st),'Bahnhöfe',len(known),'Buslinien',len(routes),'ohne Linie',[st[i][0] for i in range(len(st)) if i not in served][:5])
from exits import BEARING,BUS,choose,polys
al=np.array([P[i] for i in real]);ls=[(p,q) for t in tiles.values() for w_ in t for p,q in zip(w_,w_[1:])]+[q for r in rail for q in polys(r['path'].replace('L',' '))]
ex=[]
for k,b in [*BEARING.items(),*BUS.items()]:
    v=known['at-ostregion:stop:'+k] if k in BEARING else st[idx[k]][1:]
    to,c=choose(v,b,al,ls,72 if k in BEARING else 44,12 if k in BEARING else 9);ex.append(dict(stop='at-ostregion:stop:'+k if k in BEARING else idx[k],to=to,**({} if k in BEARING else {'bus':True})));print('Fortsetzung',k,to,c)
Xa=P[[i for i in range(N)]];x0,y0=Xa.min(0)-70;x1,y1=Xa.max(0)+70
tl=[dict(box=[*(round(float(v)) for v in(min(q[0] for p in t for q in p),min(q[1] for p in t for q in p),max(q[0] for p in t for q in p),max(q[1] for p in t for q in p)))],path=''.join(D(p) for p in t)) for _,t in sorted(tiles.items())]
from lanes import apply
import towns
json.dump(towns.apply(apply(dict(source=dict(name='Mobilitätsverbünde Österreich OG, Fahrplan 2027; OpenStreetMap',url='https://data.mobilitaetsverbuende.at/'),viewBox=[round(float(v)) for v in(x0,y0,x1-x0,y1-y0)],stops=st,stations={k:list(v) for k,v in known.items()},known=K,routes=routes,roads=tl,rail=rail,water=wat,exits=ex,replaces=['full-water-1','full-water-84'])),A,names,ref),open(OUT,'w'),ensure_ascii=False,separators=(',',':'))
import os;print(round(os.path.getsize(OUT)/1e6,2),'MB','Kacheln',len(tl))
