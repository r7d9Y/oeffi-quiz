"""Place stations and parallel tracks on the axes defined in vor_plan.py."""
import collections,heapq,json,math,pathlib
from vor_plan import CORRIDORS
HERE=pathlib.Path(__file__).resolve().parent
SYMBOLS=json.loads((HERE/'reference/ostregion/plan-symbols.json').read_text())['symbols']
COLORS={'S':'#009fdc','R':'#a3b1b9','REX':'#7b8085','CJX':'#9a7389','PINK':'#f58fad','S45':'#bfd730','U1':'#ed1c24','U2':'#a167ab','U3':'#f58220','U4':'#00a650','U6':'#996b3b','BB':'#2f7fc1'}
WIDTHS={'S':5.4,'R':4.7,'REX':4.7,'CJX':4.7,'PINK':7,'S45':7,'U1':7,'U2':7,'U3':7,'U4':7,'U6':7,'BB':4}
# Lines without their own track run on the closest matching one.
PREFERENCE={'S':['S','PINK','S45','REX'],'R':['R','REX','S','CJX'],'REX':['REX','CJX','R','S'],'CJX':['CJX','REX','R','S']}
def kind(name):
    if name in('S45','BB') or name[0]=='U':return name
    return next((k for k in('CJX','REX','R','S') if name.startswith(k)),'R') # excursion trains have a name
def symbol(x,y,w,h):
    """Centre, half axis and radius of a printed station symbol."""
    if abs(w-h)<1.9 and w>12.7:
        r=5.75 if w<25 else 8.2;d=(w-2*r)/2;return x,y,(d,d),r
    r=min(w,h)/2;return x,y,((w/2-r),0) if w>h else (0,(h/2-r)),r
def unit(a,b):
    d=math.dist(a,b);return (b[0]-a[0])/d,(b[1]-a[1])/d
def shift(axis,offset):
    if not offset:return list(axis)
    out=[];n=len(axis)
    for i,p in enumerate(axis):
        if i in(0,n-1):
            u=unit(axis[0],axis[1]) if i==0 else unit(axis[-2],axis[-1]);out.append((p[0]-u[1]*offset,p[1]+u[0]*offset));continue
        u,v=unit(axis[i-1],p),unit(p,axis[i+1]);c=1+u[0]*v[0]+u[1]*v[1]
        out.append((p[0]-(u[1]+v[1])*offset/c,p[1]+(u[0]+v[0])*offset/c))
    return out
def rounded(ps,radius,offset=0):
    """Replace corners by arcs; parallel lanes keep concentric arcs."""
    out=[ps[0]]
    for i in range(1,len(ps)-1):
        a,p,b=ps[i-1],ps[i],ps[i+1];u,v=unit(a,p),unit(p,b);cross=u[0]*v[1]-u[1]*v[0];ang=math.atan2(cross,u[0]*v[0]+u[1]*v[1])
        if abs(ang)<.02:continue
        t=math.tan(abs(ang)/2);r=max(5,radius-offset*math.copysign(1,ang))
        room=min(math.dist(a,p)*(1 if i==1 else .5),math.dist(p,b)*(1 if i==len(ps)-2 else .5));r=min(r,room/t*.98)
        s=(p[0]-u[0]*r*t,p[1]-u[1]*r*t);side=math.copysign(1,ang);c=(s[0]-u[1]*r*side,s[1]+u[0]*r*side)
        n=max(2,math.ceil(abs(ang)/math.radians(7)));base=math.atan2(s[1]-c[1],s[0]-c[0])
        out+=[(c[0]+r*math.cos(base+ang*k/n),c[1]+r*math.sin(base+ang*k/n)) for k in range(n+1)]
    out.append(ps[-1]);return [p for i,p in enumerate(out) if i==0 or math.dist(p,out[i-1])>.01]
def project(p,poly):
    best=(math.inf,0,p);run=0
    for a,b in zip(poly,poly[1:]):
        L=math.dist(a,b);t=max(0,min(1,((p[0]-a[0])*(b[0]-a[0])+(p[1]-a[1])*(b[1]-a[1]))/(L*L)));q=(a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1]));d=math.dist(p,q)
        if d<best[0]-1e-9:best=(d,run+t*L,q)
        run+=L
    return best
def length(poly):return sum(map(math.dist,poly,poly[1:]))
def cut(poly,lo,hi):
    out=[];run=0
    for a,b in zip(poly,poly[1:]):
        L=math.dist(a,b);s,e=max(lo,run),min(hi,run+L)
        if e-s>1e-6:
            at=lambda t:(a[0]+(b[0]-a[0])*(t-run)/L,a[1]+(b[1]-a[1])*(t-run)/L)
            if not out:out.append(at(s))
            out.append(at(e))
        run+=L
    return out
def touches(sym,poly,margin=2):
    x,y,(dx,dy),r=sym;n=9;w=abs(dx)+r+margin;h=abs(dy)+r+margin
    # Only pieces of the track whose bounding box reaches the symbol can touch it.
    if not any(min(a[0],b[0])<=x+w and max(a[0],b[0])>=x-w and min(a[1],b[1])<=y+h and max(a[1],b[1])>=y-h for a,b in zip(poly,poly[1:])):return False
    return min(min(project((x+dx*k*s,y+dy*k*s),poly)[0] for k in [i/n for i in range(n+1)]) for s in(1,-1))<r+margin
def orient(sym,poly):
    # The bounding box hides whether a slanted capsule rises or falls: it always lies across the track.
    x,y,(dx,dy),r=sym
    if not dx or not dy:return sym
    _,at,q=project((x,y),poly);piece=cut(poly,max(0,at-3),min(length(poly),at+3));u=unit(piece[0],piece[-1])
    return x,y,(dx,-dy) if abs(u[0]*dx+u[1]*dy)>abs(u[0]*dx-u[1]*dy) else (dx,dy),r
def build():
    places={};problems=[];corridors=[]
    symbols=[symbol(*s) for s in SYMBOLS]
    for c in CORRIDORS:
        lanes=[]
        for cls,where,o in c['lanes']:
            poly=rounded(where,c['r']) if isinstance(where,list) else rounded(shift(c['axis'],where),c['r'],where)
            lanes.append(dict(cls=cls,poly=poly,own=isinstance(where,list),routes=o.get('routes'),start=o.get('start'),end=o.get('end')))
        axis=rounded(c['axis'],c['r']);fixed=dict(c.get('fixed',{}))
        if c.get('symbols',True):
            hit=[s for s in symbols if s[:2] not in c.get('ignore',()) and any(touches(s,l['poly']) for l in lanes)]
            hit.sort(key=lambda s:project(s[:2],axis)[1])
            names=[s for s in c['stations'] if s not in fixed]
            if len(hit)!=len(names):
                problems.append(f"{c['stations'][0]} – {c['stations'][-1]}: {len(names)} Namen, {len(hit)} Symbole "+str([(s[0],s[1]) for s in hit]))
            for name,s in zip(names,hit):
                wide=max(lanes,key=lambda l:-project(s[:2],l['poly'])[0]);s=orient(s,wide['poly'])
                if name in places and math.dist(places[name][:2],s[:2])>.1:problems.append(f'{name}: {places[name][:2]} / {s[:2]}')
                places.setdefault(name,s)
        for name,p in fixed.items():places.setdefault(name,(p[0],p[1],(0,0),4))
        corridors.append((c,axis,lanes,fixed))
    owners=collections.defaultdict(set)
    for name,p in places.items():owners[p[:2]].add(name)
    problems+=[f'Ein Symbol, mehrere Namen: {sorted(v)}' for v in owners.values() if len(v)>1]
    used={p[:2] for p in places.values()};problems+=[f'Symbol ohne Name: {s[:2]}' for s in symbols if s[:2] not in used]
    segments=[];graph=collections.defaultdict(list)
    for c,axis,lanes,fixed in corridors:
        names=c['stations'];at={n:project(fixed.get(n) or places[n][:2],axis)[1] for n in names if n in fixed or n in places}
        known=[i for i,n in enumerate(names) if n in at]
        for i,j in zip(known,known[1:]):
            for k in range(i+1,j):at[names[k]]=at[names[i]]+(at[names[j]]-at[names[i]])*(k-i)/(j-i);q=cut(axis,at[names[k]]-.01,at[names[k]]+.01)[0];places.setdefault(names[k],(q[0],q[1],(0,0),4))
        if any(at[b]-at[a]<3 for a,b in zip(names,names[1:])):problems.append('Reihenfolge '+names[0]+' – '+names[-1])
        for l in lanes:
            lo=names.index(l['start']) if l['start'] else 0;hi=names.index(l['end']) if l['end'] else len(names)-1;L=length(l['poly'])
            for i in range(lo,hi):
                a,b=names[i],names[i+1]
                s=0 if i==lo and (not l['start'] or l['own']) else project(fixed.get(a) or places[a][:2],l['poly'])[1]
                e=L if i==hi-1 and not l['end'] else project(fixed.get(b) or places[b][:2],l['poly'])[1]
                seg=dict(cls=l['cls'],points=cut(l['poly'],s,e),ends=(a,b),only=l['routes'],routes=set());segments.append(seg)
        for i in range(len(names)-1):
            here=[s for s in segments if s['ends']==(names[i],names[i+1])];w=at[names[i+1]]-at[names[i]]
            graph[names[i]].append((names[i+1],w,here));graph[names[i+1]].append((names[i],w,here))
    return places,segments,graph,problems
def choose(name,lanes):
    """Pick the lane of one line between neighbouring stations and its rank."""
    k=kind(name);own=[s for s in lanes if s['only'] and name in s['only']]
    if own:return own[0],0
    free=[s for s in lanes if not s['only']]
    for rank,cls in enumerate(PREFERENCE.get(k,[k])):
        for s in free:
            if s['cls']==cls:return s,rank
    return None,9
def path(graph,name,a,b):
    queue=[(0,0,a)];dist={a:0};prev={};n=0
    while queue:
        d,_,x=heapq.heappop(queue)
        if d>dist[x]:continue
        if x==b:
            out=[]
            while x!=a:x,s=prev[x];out.append(s)
            return out[::-1]
        for y,w,lanes in graph[x]:
            s,rank=choose(name,lanes)
            if s is None:continue
            e=d+w*(1+rank*.4)
            if e<dist.get(y,math.inf):dist[y]=e;prev[y]=(x,s);n+=1;heapq.heappush(queue,(e,n,y))
    return None
if __name__=='__main__':
    p,s,g,problems=build();print(len(p),len(s));print('\n'.join(problems))
