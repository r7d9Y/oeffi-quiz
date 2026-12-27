# Last touches: every stop that still has a conflict looks for the closest free place on the grid.
import math
from shapely.geometry import LineString,Point
from shapely import STRtree
def tidy(P,R,ed,B,need,free,stops,water,octi_path,river,bank,log=print):
    """P positions (changed in place), ed edges (first B are roads), water [(line, half width)], stops = indices of real stops"""
    at={}
    for i,(a,b) in enumerate(ed): at.setdefault(a,[]).append(i);at.setdefault(b,[]).append(i)
    T=lambda i:(float(P[i][0]),float(P[i][1]));hw=lambda i:1 if i<B else 3
    path=lambda i:octi_path(T(ed[i][0]),T(ed[i][1]))
    L=[LineString(path(i)) for i in range(len(ed))];stopset=set(stops)
    def trees(): return STRtree(L),STRtree([Point(T(i)) for i in stops])
    def hard(v,tl,tp,moving=None):
        """conflicts of v and of its lines"""
        c=0;p=Point(T(v))
        if v in stopset:
            for j in tp.query(p.buffer(17)):
                w=stops[j]
                if w!=v and math.dist(T(w),T(v))<16: c+=10
            for line,h in water:
                if line.distance(p)<h+R[v]+.6: c+=10
            for j in tl.query(p.buffer(R[v]+6)):
                if v not in ed[j] and L[j].distance(p)<R[v]+hw(j)+.8: c+=10
        soft=0
        for i in at.get(v,()):
            q=path(i);l=LineString(q);soft+=.8*(len(q)>2)+(3 if l.length<16 and i<B else 0)
            for j in tp.query(l.buffer(10)):
                w=stops[j]
                if w not in ed[i] and l.distance(Point(T(w)))<R[w]+hw(i)+.8: c+=10
            if not need[i] and l.distance(bank[0])<bank[1]+hw(i)+.3: c+=6
            g=l.intersection(river);k=0 if g.is_empty else len(getattr(g,'geoms',[g]))
            c+=8*(k!=need[i])
            for j in tl.query(l):
                if j!=i and not set(ed[j])&set(ed[i]) and l.crosses(L[j]): soft+=1.5
            for j in at[v]:
                if j!=i:
                    o=path(j);u=lambda q:(q[1],q[0]) if q[0]==T(v) else (q[-2],q[-1]);(a,b),(d,e)=u(q),u(o)
                    x=(a[0]-b[0],a[1]-b[1]);y=(d[0]-e[0],d[1]-e[1])
                    if (x[0]*y[0]+x[1]*y[1])/(math.hypot(*x)*math.hypot(*y)+1e-9)>.95: c+=5
        return c,soft
    for turn in range(5):
        tl,tp=trees();todo=[]
        for v in stops:
            if v>=free: continue
            p=Point(T(v))
            if any(line.distance(p)<h+R[v]+.6 for line,h in water): todo.append(v)
            for j in tl.query(p.buffer(R[v]+6)):
                if v not in ed[j] and L[j].distance(p)<R[v]+hw(j)+.8: todo+=[v,*[w for w in ed[j] if w<free]]
        g_=[i for i in range(len(ed)) if (lambda g:0 if g.is_empty else len(getattr(g,'geoms',[g])))(L[i].intersection(river))!=need[i]]
        g_+=[i for i in range(len(ed)) if not need[i] and L[i].distance(bank[0])<bank[1]+hw(i)+.3]
        todo+=[w for i in g_ for w in ed[i] if w<free];todo=list(dict.fromkeys(todo));log('Feinschliff',turn,len(todo))
        if not todo: break
        for v in todo:
            tl,tp=trees();h0,s0=hard(v,tl,tp);old=P[v].copy()
            if h0==0: continue
            best=(h0+s0,old);n=6+4*turn
            for dx in range(-n,n+1):
                for dy in range(-n,n+1):
                    d=math.hypot(dx,dy)*6
                    if (dx or dy) and d*.05<best[0]:
                        P[v]=old+(dx*6,dy*6)
                        if v in stopset and any(line.distance(Point(T(v)))<h+R[v]+.6 for line,h in water): continue
                        h,s=hard(v,tl,tp)
                        if h+s+d*.05<best[0]-1e-6: best=(h+s+d*.05,P[v].copy())
            P[v]=best[1]
            for i in at.get(v,()): L[i]=LineString(path(i))
