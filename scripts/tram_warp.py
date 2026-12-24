"""Map the Vienna tram drawing onto the VOR plan with a smooth deformation."""
import math
def solve(rows,rhs):
    n=len(rows);m=[list(r)+list(v) for r,v in zip(rows,rhs)]
    for i in range(n):
        k=max(range(i,n),key=lambda j:abs(m[j][i]));m[i],m[k]=m[k],m[i];pivot=m[i]
        for j in range(i+1,n):
            f=m[j][i]/pivot[i]
            if f:m[j]=[a-f*b for a,b in zip(m[j],pivot)]
    out=[None]*n
    for i in reversed(range(n)):
        out[i]=[(m[i][n+c]-sum(m[i][j]*out[j][c] for j in range(i+1,n)))/m[i][i] for c in range(len(rhs[0]))]
    return out
def spline(pairs,smooth):
    """Thin-plate spline through station pairs (source, target)."""
    src=[a for a,_ in pairs];n=len(src);U=lambda d:0 if d<1e-9 else d*d*math.log(d)
    s=1000;P=[(x/s,y/s) for x,y in src]
    rows=[[U(math.dist(p,q))+(smooth if i==j else 0) for j,q in enumerate(P)]+[1,*p] for i,p in enumerate(P)]
    rows+=[[1]*n+[0]*3,[p[0] for p in P]+[0]*3,[p[1] for p in P]+[0]*3]
    w=solve(rows,[list(b) for _,b in pairs]+[[0,0]]*3)
    def f(p):
        q=(p[0]/s,p[1]/s);k=[U(math.dist(q,a)) for a in P]+[1,*q]
        return tuple(sum(a*b[c] for a,b in zip(k,w)) for c in(0,1))
    return f
def nearest(p,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];L=dx*dx+dy*dy;t=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/L)) if L else 0
    return a[0]+t*dx,a[1]+t*dy
