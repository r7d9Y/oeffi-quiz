"""Find trams hidden under a parallel rail line on the regional map."""
import collections,json,math,pathlib,re,sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
n=json.loads((ROOT/'src/data/networks/ostregion.json').read_text());m=n['map'];mode={r['id']:r for r in n['routes']};name={s['id']:s['name'] for s in n['stops']}
def points(p):
    v=list(map(float,re.findall(r'-?\d+(?:\.\d+)?',p)));return list(zip(v[::2],v[1::2]))
def nearest(p,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];L=dx*dx+dy*dy;t=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/L)) if L else 0
    return math.dist(p,(a[0]+t*dx,a[1]+t*dy))
rail=[];tram=[];knots=[]
for s in m['segments']:
    ps=points(s['path'])
    if mode[s['routeIds'][0]]['mode']=='tram':tram.append((s,ps))
    else:rail+=[(a,b,2.1 if s['layer']>=22 else 1.7,s['routeIds']) for a,b in zip(ps,ps[1:]) if math.dist(a,b)>.05]
for r in n['routes']:
    if r['mode']!='tram':
        for k in r['stopIds']:
            sh=m['stationShapes'].get(k);p=m['positions'][k];x,y=p['x'],p['y']
            if sh:
                # Capsule axis: the first line of the outline runs along it.
                v=list(map(float,re.findall(r'-?\d+(?:\.\d+)?',sh['path'])));r=v[4]
                w,h=sh['width']/2-r,sh['height']/2-r;up=(v[2]-v[0])*(v[3]-v[1])<0
                knots.append(((x-w,y+(h if up else -h)),(x+w,y-(h if up else -h)),r+3))
            else:knots.append(((x,y),(x,y),8.2))
hidden=collections.defaultdict(float)
for s,ps in tram:
    for a,b in zip(ps,ps[1:]):
        L=math.dist(a,b)
        if L<.05:continue
        u=((b[0]-a[0])/L,(b[1]-a[1])/L);k=max(1,round(L/2))
        for i in range(k):
            t=(i+.5)/k;p=(a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t)
            if any(nearest(p,c,d)<r for c,d,r in knots):continue
            for c,d,w,ids in rail:
                if min(abs(c[0]-p[0]),abs(d[0]-p[0]))>300 and (c[0]-p[0])*(d[0]-p[0])>0:continue
                D=math.dist(c,d)
                if abs(u[0]*(d[1]-c[1])-u[1]*(d[0]-c[0]))/D<.3 and nearest(p,c,d)<w+1.2+1.1:
                    hidden[mode[s['routeIds'][0]]['name'],name[s['stopIds'][0]]+' – '+name[s['stopIds'][1]],mode[ids[0]]['name']]+=L/k;break
for k,v in sorted(hidden.items(),key=lambda x:-x[1]):print(round(v,1),*k)
bad={k:v for k,v in hidden.items() if v>6}
print(len(bad),'verdeckte Abschnitte')
if bad:sys.exit(1)
