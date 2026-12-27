"""Schematic Vienna trams for the regional map, in the style of the network plan.

Rail stations stay where the VOR plan has them. Tram stops between them are laid
out on horizontal, vertical and 45-degree axes, evenly spaced; lines sharing a
street run side by side and share an elongated stop symbol.
"""
import collections,itertools,math,re
from tram_warp import spline,nearest
from vor_layout import cut,length,project,rounded,shift,unit
LANE=2.9;WIDTH=2.3;COLOR='#d8323c';STOP=2.6;GAP=8.5
# Line D runs west of the Franz-Josefs-Bahn instead of on its tracks.
# Line 31 crosses the whole Danube before it turns towards Floridsdorf; the 27
# stays north of the 26 after Prinzgasse.
VIA={('Nußdorf','Spittelau'):[(1601,785.5),(1601,839.1)],('Friedrich-Engels-Platz','Floridsdorf'):[(1798,752.6),(1818.6,752.6)],
     ('Prinzgasse','Aspern Nord'):[(2326,925),(2354,953)],('Prinzgasse','Hausfeldstraße'):[(2271.6,934.6),(2312,934.6),(2320,942.6)]}
# Stops kept on their own bank of the Danube and Donaukanal or side of the railway.
AT={'Obere Augartenstraße':(1742.3,940.5),'Obere Donaustraße':(1742.3,956),'Karmeliterplatz':(1803.9,1002.5),'Gredlerstraße':(1803.9,1011.8),'Marienbrücke':(1803.9,1021),
    'Floridsdorfer Brücke':(1773.3,777.3),'Hubertusdamm':(1795.3,755.3),'Matthäus-Jiszda-Straße':(1804.8,752.6),
    'Prinzgasse':(2262,925),'Schukowitzgasse':(2329.5,928.5),'Aspern Nord, Mayrederbrücke':(2338.5,937.5),'Zanggasse':(2291,934.6),'Am Heidjöchl':(2310,934.6)}
def parse(path):
    v=list(map(float,re.findall(r'-?\d+(?:\.\d+)?',path)));return list(zip(v[::2],v[1::2]))
key=lambda a,b:(a,b) if a<b else (b,a)
def corridors(m,routes,xy):
    """Adjacent stops with their lines; lines passing a stop without halting share its track."""
    trams={r['id'] for r in routes};ids={s for r in routes for s in r['stopIds']};edges=collections.defaultdict(set)
    for seg in m['segments']:
        only=[r for r in seg['routeIds'] if r in trams]
        if not only:continue
        ps=parse(seg['path']);a,c=seg['stopIds'];on=[]
        for k in ids-{a,c}:
            run=0;best=(9,0)
            for p,q in zip(ps,ps[1:]):
                n=nearest(xy[k],p,q);d=math.dist(n,xy[k])
                if d<best[0]:best=(d,run+math.dist(p,n))
                run+=math.dist(p,q)
            if best[0]<3 and 5.2<best[1]<run-5.2:on.append((best[1],k))
        seq=[a]+[k for _,k in sorted(on)]+[c]
        for x,y in zip(seq,seq[1:]):edges[key(x,y)]|=set(only)
    return edges
def split(edges,fixed):
    near=collections.defaultdict(set)
    for a,b in edges:near[a].add(b);near[b].add(a)
    knots={s for s in near if len(near[s])!=2 or s in fixed or len({frozenset(edges[key(s,n)]) for n in near[s]})>1}
    chains=[];seen=set()
    for a in sorted(knots):
        for n in sorted(near[a]):
            if key(a,n) in seen:continue
            c=[a,n];seen.add(key(a,n))
            while c[-1] not in knots:
                x=next(s for s in near[c[-1]] if s!=c[-2]);seen.add(key(c[-1],x));c.append(x)
            chains.append((c,sorted(edges[key(a,n)])))
    return knots,chains
def shapes(a,b):
    """Paths between two points that only use the eight plan directions."""
    dx,dy=b[0]-a[0],b[1]-a[1];sx,sy=math.copysign(1,dx),math.copysign(1,dy);g=min(abs(dx),abs(dy));out=[]
    wide=abs(dx)>abs(dy);rest=abs(abs(dx)-abs(dy));s=(sx,0) if wide else (0,sy)
    for f in(0,.25,.5,.75,1):
        p=(a[0]+s[0]*rest*f,a[1]+s[1]*rest*f);q=(p[0]+sx*g,p[1]+sy*g);out.append([a,p,q,b])
    for f in(0,.3,.7,1):
        p=(a[0]+sx*g*f,a[1]+sy*g*f);q=(p[0]+s[0]*rest,p[1]+s[1]*rest);out.append([a,p,q,b])
    out+=[[a,(b[0],a[1]),b],[a,(a[0],b[1]),b]]
    # Parallel to a rail line between two shared stations.
    d=math.dist(a,b)
    if d>1:
        u=unit(a,b)
        if min(abs(u[0]),abs(u[1]),abs(abs(u[0])-abs(u[1])))<.06:
            for o in(7,10,13,17,22,26):
                if d>2*o+6:
                    for w in(o,-o):out.append([a,(a[0]+u[0]*o-u[1]*w,a[1]+u[1]*o+u[0]*w),(b[0]-u[0]*o-u[1]*w,b[1]-u[1]*o+u[0]*w),b])
    res=[]
    for ps in out:
        c=[ps[0]]
        for p in ps[1:]:
            if math.dist(p,c[-1])>1.2:c.append(p)
        if math.dist(c[-1],b)>1e-6:c[-1]=b
        if len(c)>1 and c not in res:res.append(c)
    return res
def along(ps,n):
    L=length(ps);out=[];run=0;i=0;seg=list(zip(ps,ps[1:]))
    for k in range(1,n+1):
        t=L*k/(n+1)
        while i<len(seg)-1 and run+math.dist(*seg[i])<t:run+=math.dist(*seg[i]);i+=1
        a,b=seg[i];d=math.dist(a,b) or 1;f=(t-run)/d;out.append((a[0]+(b[0]-a[0])*f,a[1]+(b[1]-a[1])*f))
    return out
class Field:
    """Distance to the rail drawing, sampled once per grid cell."""
    def __init__(self,rail,symbols):
        self.lines=[(a,b) for s in rail for p in [parse(s['path'])] for a,b in zip(p,p[1:])];self.symbols=symbols;self.cache={}
        self.cells=collections.defaultdict(list)
        for i,(a,b) in enumerate(self.lines):
            for x in range(int(min(a[0],b[0])-12)//12,int(max(a[0],b[0])+12)//12+1):
                for y in range(int(min(a[1],b[1])-12)//12,int(max(a[1],b[1])+12)//12+1):self.cells[x,y].append(i)
    def track(self,p):
        k=(round(p[0]),round(p[1]))
        if k not in self.cache:self.cache[k]=min((math.dist(k,nearest(k,*self.lines[i])) for i in self.cells.get((k[0]//12,k[1]//12),())),default=12)
        return self.cache[k]
    def parallel(self,p,u):
        # Distance to the nearest rail line running in the same direction.
        k=(round(p[0]),round(p[1]),round(math.degrees(math.atan2(u[1],u[0]))/22.5)%8)
        if k not in self.cache:
            q=k[:2];self.cache[k]=min((math.dist(q,nearest(q,*l)) for l in (self.lines[i] for i in self.cells.get((q[0]//12,q[1]//12),())) if (d:=math.dist(*l))>.05 and abs(u[0]*(l[1][1]-l[0][1])-u[1]*(l[1][0]-l[0][0]))/d<.35),default=12)
        return self.cache[k]
    def symbol(self,p):
        k=('s',p[0]//60,p[1]//60)
        if k not in self.cache:self.cache[k]=[(a,b,r) for a,b,r in self.symbols if abs(k[1]*60+30-a[0])<=90 and abs(k[2]*60+30-a[1])<=90]
        return min((math.dist(p,nearest(p,a,b))-r for a,b,r in self.cache[k] if abs(p[0]-a[0])<60 and abs(p[1]-a[1])<60),default=50)
def layout(m,positions,routes,byid,rail,places):
    old={k:(p['x'],p['y']) for k,p in m['positions'].items()};fixed={k:(p['x'],p['y']) for k,p in positions.items()}
    f=spline([(old[s],p) for s,p in fixed.items() if s in old and 'at-vienna' in byid[s]['regionIds']],2e-4)
    edges=corridors(m,routes,old);knots,chains=split(edges,fixed)
    goal={s:fixed.get(s) or f(old[s]) for c,_ in chains for s in c};pos={s:goal[s] if s in fixed else AT.get(byid[s]['name'],goal[s]) for s in knots}
    symbols=[((x-dx,y-dy),(x+dx,y+dy),r) for x,y,(dx,dy),r in places.values()];field=Field(rail,symbols)
    paths={};taken=collections.defaultdict(set);cell=lambda p:(int(p[0]//10),int(p[1]//10))
    def marks(i,ps):
        c,_=chains[i];st=along(ps,len(c)-2);n=max(2,int(length(ps)/4));return [('s',p) for p in st]+[('t',p) for p in along(ps,n)]
    def put(i,ps):
        for k in [k for k,v in taken.items() if any(e[0]==i for e in v)] if i in paths else []:taken[k]={e for e in taken[k] if e[0]!=i}
        paths[i]=ps
        for t,p in marks(i,ps):taken[cell(p)].add((i,t,p))
    def beside(i):
        # Neighbouring rail stations: run directly next to the rail line.
        c=chains[i][0]
        if len(c)>2 or c[0] not in fixed or c[1] not in fixed:return False
        a,b=fixed[c[0]],fixed[c[1]];return math.dist(a,b)<60 and field.track(((a[0]+b[0])/2,(a[1]+b[1])/2))<1.5
    def cost(i,ps,limit=math.inf):
        c,rs=chains[i];n=len(c)-2;st=along(ps,n);L=length(ps);a,b=ps[0],ps[-1];total=0
        for q,r,s in zip(ps,ps[1:],ps[2:]):
            u,v=unit(q,r),unit(r,s);d=u[0]*v[0]+u[1]*v[1];total+=2.2 if d>.5 else 4.5 if d>-.1 else 40
        for s,p in zip(c[1:-1],st):total+=min(math.dist(p,goal[s])**2/160,14)/max(1,n**.5)
        gap=L/(n+1);need=GAP if n else 7
        if gap<need:total+=(need-gap)**2*1.6*(n+1)**.5
        half=(len(rs)-1)*LANE/2
        for p in st:
            d=field.track(p);e=field.symbol(p);w=STOP+3+half*.6
            if d<w:total+=(w-d)**2*.5
            if e<STOP+1.5:total+=(STOP+1.5-e)**2*.8
        if total>limit:return total
        for q,r in zip(ps,ps[1:]):
            # A tram may cross a rail line but must not hide underneath it.
            d=math.dist(q,r);u=unit(q,r);k=max(1,int(d/4))
            for e in range(k):
                p=(q[0]+(r[0]-q[0])*(e+.5)/k,q[1]+(r[1]-q[1])*(e+.5)/k)
                if field.symbol(p)<2:continue
                w=field.parallel(p,u)
                if w<5.2+half:total+=(5.2+half-w)*1.6
        for t,p in marks(i,ps):
            end=min(math.dist(p,a),math.dist(p,b))
            if t=='t' and end>7:
                d=field.track(p)
                if d<4+half*.6:total+=(4+half*.6-d)*.4
            if total>limit:return total
            x,y=cell(p)
            for k in ((x+u,y+v) for u in(-1,0,1) for v in(-1,0,1)):
                for j,o,q in taken.get(k,()):
                    if j==i:continue
                    d=math.dist(p,q)
                    if t=='s' and o=='s' and d<GAP:total+=(GAP-d)**2*.35
                    elif t=='s' and o=='t' and d<5.5+half and end>5:total+=(5.5+half-d)*.5
                    elif t=='t' and o=='t' and d<4.5+half and end>9:total+=(4.5+half-d)*.22
        for s,p in ((c[0],a),(c[-1],b)):
            pass
        return total
    def best(i,at):
        c=chains[i][0]
        if beside(i):return 0,0,[at(c[0]),at(c[-1])]
        ends=(byid[c[0]]['name'],byid[c[-1]]['name'])
        for e,step in ((ends,1),(ends[::-1],-1)):
            if e in VIA:return 0,0,[at(c[0]),*VIA[e][::step],at(c[-1])]
        top=(1e9,0,None)
        for k,p in enumerate(shapes(at(c[0]),at(c[-1]))):
            t=cost(i,p,top[0])
            if t<top[0]:top=(t,k,p)
        return top
    touching=collections.defaultdict(list)
    for i,(c,_) in enumerate(chains):
        for s in {c[0],c[-1]}:touching[s].append(i)
    def loop(i):return chains[i][0][0]==chains[i][0][-1]
    for i in range(len(chains)):
        if not loop(i):put(i,best(i,pos.get)[2])
    free=sorted(s for s in knots if s not in fixed and byid[s]['name'] not in AT)
    def knot(s,p):
        t=math.dist(p,goal[s])**2/110;d=field.track(p);e=field.symbol(p)
        if d<7:t+=(7-d)**2*.6
        if e<5:t+=(5-e)**2
        for o in knots:
            if o!=s:
                d=math.dist(p,pos[o])
                if d<GAP+1:t+=(GAP+1-d)**2*.8
        x,y=cell(p)
        for k in ((x+u,y+v) for u in(-1,0,1) for v in(-1,0,1)):
            for j,o,q in taken.get(k,()):
                if j not in touching[s] and (d:=math.dist(p,q))<6:t+=(6-d)*(.8 if o=='s' else .4)
        return t
    for sweep in range(9):
        step=(9,6,4,3,2,1.5,1,1,.5)[sweep]
        for s in free:
            mine=[i for i in touching[s] if not loop(i)];others=[pos[chains[i][0][0] if chains[i][0][-1]==s else chains[i][0][-1]] for i in mine]
            here=pos[s];cand=[here]+[(here[0]+u*step,here[1]+v*step) for u in(-1,0,1) for v in(-1,0,1) if u or v]
            # Points that line up with two neighbours at once remove bends.
            for p,q in itertools.combinations(others,2):
                for u in((1,0),(0,1),(1,1),(1,-1)):
                    for v in((1,0),(0,1),(1,1),(1,-1)):
                        det=u[0]*v[1]-u[1]*v[0]
                        if det:
                            k=((q[0]-p[0])*v[1]-(q[1]-p[1])*v[0])/det;x=(p[0]+u[0]*k,p[1]+u[1]*k)
                            if math.dist(x,goal[s])<26:cand.append(x)
            for p in others:
                for u in((1,0),(0,1),(.7071,.7071),(.7071,-.7071)):
                    k=(here[0]-p[0])*u[0]+(here[1]-p[1])*u[1];x=(p[0]+u[0]*k,p[1]+u[1]*k)
                    if math.dist(x,goal[s])<26:cand.append(x)
            top=None
            for p in cand:
                t=knot(s,p);new=[]
                if top and t>=top[0]:continue
                for i in mine:
                    r=best(i,lambda x:p if x==s else pos[x]);t+=r[0];new.append((i,r[2]))
                    if top and t>=top[0]:break
                else:top=(t,p,new)
            pos[s]=top[1]
            for i,ps in top[2]:put(i,ps)
        for i in range(len(chains)):
            if not loop(i):put(i,best(i,pos.get)[2])
    return chains,pos,paths,fixed,{i for i in range(len(chains)) if beside(i)},field
def order(rid):
    n=rid.rsplit(':',1)[1];return (int(n),'') if n.isdigit() else (999,n)
def build(m,positions,routes,byid,rail,places):
    chains,pos,paths,fixed,besides,field=layout(m,positions,routes,byid,rail,places)
    out=[];spots={};symbol={};ends=collections.defaultdict(list);lanes=[];share={}
    for i,(c,rs) in enumerate(chains):
        if i not in paths:
            # A terminal loop back to the same knot: a small diamond next to it.
            x,y=pos[c[0]];n=len(c)-1;r=GAP*n/4;paths[i]=[(x,y),(x+r,y-r),(x+2*r,y),(x+r,y+r),(x,y)]
        ps=paths[i];ux,uy=ps[-1][0]-ps[0][0],ps[-1][1]-ps[0][1];sign=1 if (ux,uy)>(0,0) else -1;rs=sorted(rs,key=order);n=len(c)-1;L=length(ps)
        base=rounded(ps,5)
        side=sign
        if i in besides:
            # Take the side with more room, e.g. north of the Badner Bahn at Eichenstraße.
            u=unit(ps[0],ps[-1]);c0=((ps[0][0]+ps[-1][0])/2,(ps[0][1]+ps[-1][1])/2);w=4.8+(len(rs)-1)*LANE
            room={g:field.track((c0[0]-u[1]*w*g,c0[1]+u[0]*w*g)) for g in(1,-1)}
            if room[side]+1<room[-side]:side=-side
        for k,r in enumerate(rs):
            off=((k-(len(rs)-1)/2)*LANE)*sign+((4.8+(len(rs)-1)*LANE/2)*side if i in besides else 0);poly=rounded(shift(ps,off),5+abs(off) ,off) if len(ps)>1 else ps
            lanes.append((i,r,poly));ends[c[0],r].append(poly[0]);ends[c[-1],r].append(poly[-1])
        B=length(base);share[i]=[project(AT[s],base)[1]/B if (s:=byid[x]['name']) in AT else k/n for k,x in enumerate(c)]
        for k,s in enumerate(c):
            t=B*share[i][k];piece=cut(base,max(0,t-1),min(B,t+1));p=cut(base,max(0,t-.01),min(B,t+.01))[0]
            u=unit(piece[0],piece[-1]);h=(len(rs)-1)*LANE/2
            if s not in fixed:
                if 0<k<n:spots[s]=p
                else:spots[s]=pos[s]
                if h>symbol.get(s,(0,))[0]:symbol[s]=(h,(-u[1]*h,u[0]*h))
    for i,r,poly in lanes:
        c=chains[i][0];n=len(c)-1;L=length(poly)
        mean=lambda s:tuple(sum(v)/len(ends[s,r]) for v in zip(*ends[s,r]))
        for k in range(n):
            pts=cut(poly,L*share[i][k],L*share[i][k+1])
            if k==0:pts=[mean(c[0])]+pts
            if k==n-1:pts=pts+[mean(c[-1])]
            pts=[p for j,p in enumerate(pts) if j==0 or math.dist(p,pts[j-1])>.05]
            out.append({'id':f'tram-{len(out)}','stopIds':[c[k],c[k+1]],'routeIds':[r],'path':' '.join(('L' if j else 'M')+f'{x:.1f} {y:.1f}' for j,(x,y) in enumerate(pts)),'color':COLOR,'width':WIDTH,'layer':10})
    return {s:{'x':round(p[0],1),'y':round(p[1],1)} for s,p in spots.items()},out,{s:d for s,(h,d) in symbol.items()}
