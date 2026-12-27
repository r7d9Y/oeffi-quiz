# Where lines leave the region: choose the free direction of the dotted stub.
import math,re
import numpy as np
BEARING={'linz-donau-hauptbahnhof':(-1,0),'kittsee-bahnhof':(.4,-1),'nickelsdorf-bahnhof':(1,.3),'unterretzbach-bahnhof':(0,-1),'garsten-bahnhof':(0,1),'st-pantaleon':(-.3,-1),'friedberg-bahnhof':(0,1),'gmund-bahnhof':(-1,-.4),'bernhardsthal-bahnhof':(.5,-1),'marchegg-bahnhof':(1,0),'mogersdorf':(1,0),'jennersdorf':(-1,.3),'weyer-enns-bahnhof':(0,1),'pamhagen-bahnhof':(.4,1),'semmering-bahnhof':(-1,.6),'sopron-palyaudvar':(1,.2)}
BUS={'Rudersdorf Abzweigung Bergen':(-1,.3),'Markt Allhau Park-and-Ride':(-1,.3)}
def choose(p,want,points,segs,length,clear):
    """end point of the stub: free of stops and lines, close to the real direction"""
    p=np.array(p,float);w=np.array(want,float)/math.hypot(*want);best=None
    for k in range(8):
        d=np.array([math.cos(k*math.pi/4),math.sin(k*math.pi/4)])
        for L in(length,length*.7):
            t=np.linspace(.18,1.12,14)[:,None]*L*d+p;c=2.2*(1-d@w)+(L<length)*.3+4*(d@w<-.1) # never back into the region
            q=points[np.hypot(*(points-p).T)<length*2.5];q=q[np.hypot(*(q-p).T)>.5]
            if len(q): c+=6*max(0,clear-np.min(np.hypot(*(t[:,None]-q[None]).transpose(2,0,1))))/clear
            near=[s for s in segs if min(s[0][0],s[1][0])<p[0]+2*length and max(s[0][0],s[1][0])>p[0]-2*length and min(s[0][1],s[1][1])<p[1]+2*length and max(s[0][1],s[1][1])>p[1]-2*length]
            for a,b in near:
                a,b=np.array(a,float),np.array(b,float);u=b-a;s=np.clip(((t-a)@u)/max(u@u,1e-9),0,1)[:,None];m=np.hypot(*(t-a-s*u).T)
                c+=3*float((m[3:]<clear*.7).any())+2*float((m[-1]<clear*.7))
            if best is None or c<best[0]-1e-9: best=(c,(p+d*L).round(1).tolist())
    return best[1],round(best[0],1)
def polys(path):
    n=[(float(a),float(b)) for a,b in re.findall(r'(-?[\d.]+)[ ,](-?[\d.]+)',path)];return list(zip(n,n[1:]))
