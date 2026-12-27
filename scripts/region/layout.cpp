// Octilinear layout of a very large bus map by tiled simulated annealing.
// Every tile is solved on its own copy; tiles of one colour never touch, so the result does not depend on threads.
#include <bits/stdc++.h>
#include <thread>
#include <atomic>
using namespace std;
const double PITCH=6,SPACE=36,Q=M_PI/4; const int RIV=4;
struct Rng{uint64_t s;uint32_t u(){s+=0x9e3779b97f4a7c15ull;uint64_t z=s;z=(z^(z>>30))*0xbf58476d1ce4e5b9ull;z=(z^(z>>27))*0x94d049bb133111ebull;return (z^(z>>31))>>32;}double d(){return u()/4294967296.0;}};
struct Edge{int a,b;double dx,dy,want;int need[RIV];bool rail;};struct Turn{int v,e,f;double w;};struct Seg{double x1,y1,x2,y2,hw;int r;};
int N,F,E,B;vector<double>X,Y,R,HX,HY;vector<Edge>ed;vector<Turn>tu;vector<vector<int>>at,ta;unordered_set<uint64_t>may;vector<Seg>city,riv;vector<char>onlyThese;double cityEdge=1;
static inline double side(double ax,double ay,double bx,double by,double cx,double cy){return (bx-ax)*(cy-ay)-(by-ay)*(cx-ax);}
static inline bool cross(double ax,double ay,double bx,double by,double cx,double cy,double dx,double dy){return side(ax,ay,bx,by,cx,cy)*side(ax,ay,bx,by,dx,dy)<0&&side(cx,cy,dx,dy,ax,ay)*side(cx,cy,dx,dy,bx,by)<0;}
static inline double dist(double px,double py,double ax,double ay,double bx,double by){double u=bx-ax,v=by-ay,t=((px-ax)*u+(py-ay)*v)/max(u*u+v*v,1e-9);t=min(1.,max(0.,t));return hypot(px-ax-t*u,py-ay-t*v);}
struct Local{ // one tile
  double x0,y0,x1,y1;vector<int>nodes,edges;vector<int>fre;unordered_map<int,int>nl,el;
  vector<double>x,y,r;vector<int>ea,eb;vector<vector<int>>lat;vector<char>isfree;
  double gx,gy;int gw,gh;static constexpr double C=48;vector<vector<int>>gn,ge,gc,gr;vector<int>sn,se,sc,sr;int tick=0;vector<char>in,ein;
  double strict=1;int lo(double v,double g,int m){return max(0,min(m-1,(int)floor((v-g)/C)));}
  template<class Fn>void over(double ax,double ay,double bx,double by,Fn f){int a=lo(ax,gx,gw),b=lo(bx,gx,gw),c=lo(ay,gy,gh),d=lo(by,gy,gh);for(int i=a;i<=b;i++)for(int j=c;j<=d;j++)f(i*gh+j);}
  void eAdd(int i){int a=ea[i],b=eb[i];over(min(x[a],x[b]),min(y[a],y[b]),max(x[a],x[b]),max(y[a],y[b]),[&](int c){ge[c].push_back(i);});}
  void eDel(int i){int a=ea[i],b=eb[i];over(min(x[a],x[b]),min(y[a],y[b]),max(x[a],x[b]),max(y[a],y[b]),[&](int c){auto&l=ge[c];for(size_t k=0;k<l.size();k++)if(l[k]==i){l[k]=l.back();l.pop_back();break;}});}
  int cellN(int v){return lo(x[v],gx,gw)*gh+lo(y[v],gy,gh);}
  void nDel(int v){auto&l=gn[cellN(v)];for(size_t k=0;k<l.size();k++)if(l[k]==v){l[k]=l.back();l.pop_back();break;}}
  double ang(int i,int v){double s=ea[i]==v?1:-1;return atan2(s*(y[eb[i]]-y[ea[i]]),s*(x[eb[i]]-x[ea[i]]));}
  double edgeCost(int i){const Edge&e=ed[edges[i]];double dx=x[eb[i]]-x[ea[i]],dy=y[eb[i]]-y[ea[i]],l=hypot(dx,dy);if(l<1)return 1000;
    double m=(l-e.want)/SPACE,c;if(e.rail){c=m<0?1*m*m:.12*m;if(l<16)c+=30;}else c=m<0?8*m*m:1.1*m*m+.3*m;double ms=(l-26)/SPACE;if(ms<0&&!e.rail)c+=60*-ms;
    double ax=fabs(dx),ay=fabs(dy),off=min(min(ax,ay),fabs(ax-ay))/l;if(off>1e-6)c+=(9+34*off)*min(strict,3.);
    double t=acos(max(-1.,min(1.,(dx*e.dx+dy*e.dy)/l)))/Q;return c+(e.rail?(e.want==46?9:1.6):.7)*t*t;}
  double nodeCost(int v){int g=nodes[v];double c=0;if(g>=F)return cityCost(v);
    for(int t:ta[g]){const Turn&q=tu[t];auto p=el.find(q.e),o=el.find(q.f);if(p==el.end()||o==el.end())continue;double d=fabs(ang(p->second,v)-ang(o->second,v));if(d>M_PI)d=2*M_PI-d;
      double b=(M_PI-d)/Q;c+=q.w*(b<.01?0:b<=1?2.6+1.4*b:b<=2?4+3.5*(b-1):7.5+11*(b-2));
      if(!ed[q.e].rail){auto len=[&](int i){return hypot(x[ea[i]]-x[eb[i]],y[ea[i]]-y[eb[i]]);};double u=(len(p->second)-len(o->second))/SPACE;c+=.8*min(u*u,2.);}}
    return c+spread(v)+.012*(fabs(x[v]-HX[g])+fabs(y[v]-HY[g]))/PITCH;}
  double spread(int v){double c=0;auto&o=lat[v];for(size_t i=1;i<o.size();i++)for(size_t j=0;j<i;j++){double d=fabs(ang(o[i],v)-ang(o[j],v));if(d>M_PI)d=2*M_PI-d;if(d<.77)c+=16+45*(.785-d);}return c;}
  double cityCost(int v){return .5*spread(v);}
  double nearNode(int v,int w){double need=r[v]+r[w]+(r[v]<=1||r[w]<=1?7:14),dx=x[v]-x[w],dy=y[v]-y[w];if(fabs(dx)>=need||fabs(dy)>=need)return 0;double d=hypot(dx,dy);return d<need?strict*(16+70*(1-d/need)):0;}
  double nearEdge(int v,int i){int a=ea[i],b=eb[i];double need=r[v]+(ed[edges[i]].rail?10:8.5),px=x[v],py=y[v];if(min(x[a],x[b])-px>=need||px-max(x[a],x[b])>=need||min(y[a],y[b])-py>=need||py-max(y[a],y[b])>=need)return 0;
    double d=dist(px,py,x[a],y[a],x[b],y[b]);return d<need?strict*(18+50*(1-d/need)):0;}
  double crossing(int i,int j){int a=ea[i],b=eb[i],c=ea[j],d=eb[j];if(a==c||a==d||b==c||b==d)return 0;
    if(max(x[a],x[b])<min(x[c],x[d])||max(x[c],x[d])<min(x[a],x[b])||max(y[a],y[b])<min(y[c],y[d])||max(y[c],y[d])<min(y[a],y[b]))return 0;
    if(!cross(x[a],y[a],x[b],y[b],x[c],y[c],x[d],y[d]))return 0;int p=edges[i],q=edges[j];if(p>q)swap(p,q);return may.count((uint64_t)p<<32|q)?9:(ed[p].rail||ed[q].rail)?60*min(strict,2.):130*min(strict,2.);}
  template<class Fn>void look(vector<vector<int>>&g,vector<int>&s,double ax,double ay,double bx,double by,Fn f){int m=++tick;over(ax,ay,bx,by,[&](int c){for(int k:g[c])if(s[k]!=m){s[k]=m;f(k);}});}
  double statics(int i){int a=ea[i],b=eb[i];double ax=min(x[a],x[b]),bx=max(x[a],x[b]),ay=min(y[a],y[b]),by=max(y[a],y[b]),c=0;int n[RIV]={0,0,0,0};
    look(gr,sr,ax,ay,bx,by,[&](int k){const Seg&s=riv[k];if(cross(x[a],y[a],x[b],y[b],s.x1,s.y1,s.x2,s.y2))n[s.r]++;});
    if(!ed[edges[i]].need[0])look(gr,sr,ax-22,ay-22,bx+22,by+22,[&](int k){const Seg&s=riv[k];if(s.r==0){double d=dist(s.x1,s.y1,x[a],y[a],x[b],y[b]);if(d<20)c+=strict*(6+25*(1-d/20));}});
    const Edge&e=ed[edges[i]];for(int k=0;k<3;k++)if(n[k]!=e.need[k])c+=95*min(strict,3.);
    look(gc,sc,ax,ay,bx,by,[&](int k){const Seg&s=city[k];if(cross(x[a],y[a],x[b],y[b],s.x1,s.y1,s.x2,s.y2))c+=6;});return c;}
  double nodeStatics(int v){double c=0,p=r[v]+20;look(gr,sr,x[v]-p,y[v]-p,x[v]+p,y[v]+p,[&](int k){const Seg&s=riv[k];double d=dist(x[v],y[v],s.x1,s.y1,s.x2,s.y2),n=r[v]+15;if(d<n)c+=strict*(12+40*(1-d/n));});
    look(gc,sc,x[v]-p,y[v]-p,x[v]+p,y[v]+p,[&](int k){const Seg&s=city[k];double d=dist(x[v],y[v],s.x1,s.y1,s.x2,s.y2),n=r[v]+s.hw+5;if(d<n)c+=strict*(12+40*(1-d/n));});return c;}
  vector<int>touched,aroundN;
  double cost(const vector<int>&set){double c=0;touched.clear();aroundN.clear();int mark=++tick;
    for(int v:set){in[v]=1;for(int i:lat[v])if(!ein[i]){ein[i]=1;touched.push_back(i);for(int w:{ea[i],eb[i]})if(sn[w]!=mark){sn[w]=mark;aroundN.push_back(w);}}if(lat[v].empty()&&sn[v]!=mark){sn[v]=mark;aroundN.push_back(v);}}
    for(int v:aroundN)c+=nodeCost(v);
    for(int v:set){c+=nodeStatics(v);double p=r[v]+20;look(gn,sn,x[v]-p,y[v]-p,x[v]+p,y[v]+p,[&](int w){if(!in[w])c+=nearNode(v,w);});p=r[v]+10;look(ge,se,x[v]-p,y[v]-p,x[v]+p,y[v]+p,[&](int i){if(ea[i]!=v&&eb[i]!=v&&!(in[ea[i]]&&in[eb[i]]))c+=nearEdge(v,i);});}
    for(int i:touched){c+=edgeCost(i)+statics(i);double ax=min(x[ea[i]],x[eb[i]]),bx=max(x[ea[i]],x[eb[i]]),ay=min(y[ea[i]],y[eb[i]]),by=max(y[ea[i]],y[eb[i]]),p=15;
      look(gn,sn,ax-p,ay-p,bx+p,by+p,[&](int w){if(!in[w]&&ea[i]!=w&&eb[i]!=w)c+=nearEdge(w,i);});look(ge,se,ax,ay,bx,by,[&](int j){if(!ein[j])c+=crossing(i,j);});}
    for(int v:set)in[v]=0;for(int i:touched)ein[i]=0;return c;}
  void run(double tx,double ty,double T,int moves,double T0,double T1,double st,uint64_t seed,const vector<int>&nodeList,const vector<int>&edgeList,const vector<int>&cityList,const vector<int>&rivList){
    strict=st;x0=tx;y0=ty;x1=tx+T;y1=ty+T;const double M=130;
    auto addN=[&](int g){auto it=nl.find(g);if(it!=nl.end())return it->second;int k=nodes.size();nl[g]=k;nodes.push_back(g);x.push_back(X[g]);y.push_back(Y[g]);r.push_back(R[g]);return k;};
    for(int g:nodeList)if(X[g]>=x0-M&&X[g]<x1+M&&Y[g]>=y0-M&&Y[g]<y1+M)addN(g);int inside=nodes.size();vector<char>act(E,0);
    for(int i=0;i<inside;i++){int g=nodes[i];if(g<F&&(onlyThese.empty()||onlyThese[g])&&X[g]>=x0&&X[g]<x1&&Y[g]>=y0&&Y[g]<y1)fre.push_back(i);}
    if(fre.empty())return;
    for(int i:fre){int g=nodes[i];for(int e:at[g]){act[e]=1;for(int w:{ed[e].a,ed[e].b})for(int f2:at[w])act[f2]=1;}}
    for(int e:edgeList){int a=ed[e].a,b=ed[e].b;if(!act[e]&&!(max(X[a],X[b])>=x0-M&&min(X[a],X[b])<x1+M&&max(Y[a],Y[b])>=y0-M&&min(Y[a],Y[b])<y1+M))continue;int k=edges.size();el[e]=k;edges.push_back(e);ea.push_back(addN(a));eb.push_back(addN(b));}
    int n=nodes.size();lat.assign(n,{});for(size_t i=0;i<edges.size();i++){lat[ea[i]].push_back(i);lat[eb[i]].push_back(i);}
    isfree.assign(n,0);for(int i:fre)isfree[i]=1;in.assign(n,0);ein.assign(edges.size(),0);gx=x0-M;gy=y0-M;gw=gh=(int)ceil((T+2*M)/C)+1;
    gn.assign(gw*gh,{});ge=gc=gr=gn;sn.assign(n,0);se.assign(edges.size(),0);sc.assign(city.size(),0);sr.assign(riv.size(),0);
    for(int i=0;i<n;i++)gn[cellN(i)].push_back(i);for(size_t i=0;i<edges.size();i++)eAdd(i);
    for(int k:cityList){auto&s=city[k];if(max(s.x1,s.x2)>gx&&min(s.x1,s.x2)<x1+M&&max(s.y1,s.y2)>gy&&min(s.y1,s.y2)<y1+M)over(min(s.x1,s.x2),min(s.y1,s.y2),max(s.x1,s.x2),max(s.y1,s.y2),[&](int c){gc[c].push_back(k);});}
    for(int k:rivList){auto&s=riv[k];over(min(s.x1,s.x2),min(s.y1,s.y2),max(s.x1,s.x2),max(s.y1,s.y2),[&](int c){gr[c].push_back(k);});}
    Rng g{seed};int total=moves*fre.size();vector<int>set;vector<char>seen(n,0);
    for(int m=0;m<total;m++){double t=T0*pow(T1/T0,(double)m/total);int v=fre[g.u()%fre.size()];double kind=g.d();set.assign(1,v);
      if(lat[v].size()&&kind<.16){ // a branch or a straight run together
        int e0=lat[v][g.u()%lat[v].size()];bool str=kind<.09;double a=ang(e0,v);int lim=str?16:(g.d()<.5?8:30);bool ok=true;
        if(!str){int w=ea[e0]==v?eb[e0]:ea[e0];set.assign(1,w);if(!isfree[w])continue;}
        for(int s:set)seen[s]=1;if(!str)seen[v]=1;
        for(size_t k=0;k<set.size()&&ok;k++)for(int j:lat[set[k]]){int w=ea[j]==set[k]?eb[j]:ea[j];if(seen[w])continue;if(str&&fabs(sin(ang(j,set[k])-a))>.05)continue;if(!isfree[w]){if(str)continue;ok=false;break;}if((int)set.size()>=lim){if(str)break;ok=false;break;}seen[w]=1;set.push_back(w);}
        for(int s:set)seen[s]=0;seen[v]=0;if(!ok){if(g.d()<.5&&set.size()>2&&isfree[v]){}else set.assign(1,v);}
      }
      int reach=t>2?4:g.d()<.15?6:2;double dx=((int)(g.u()%(2*reach+1))-reach)*PITCH,dy=((int)(g.u()%(2*reach+1))-reach)*PITCH;
      if(set.size()==1&&kind>.85&&lat[v].size()==2){int p=lat[v][0],q=lat[v][1];p=ea[p]==v?eb[p]:ea[p];q=ea[q]==v?eb[q]:ea[q];dx=round((x[p]+x[q])/2/PITCH)*PITCH-x[v];dy=round((y[p]+y[q])/2/PITCH)*PITCH-y[v];}
      if(dx==0&&dy==0)continue;bool ok=true;for(int s:set)if(x[s]+dx<x0-20||x[s]+dx>x1+20||y[s]+dy<y0-20||y[s]+dy>y1+20){ok=false;break;}if(!ok)continue;
      double before=cost(set);vector<int>te=touched;auto mv=[&](double u,double w){for(int i:te)eDel(i);for(int s:set){nDel(s);x[s]+=u;y[s]+=w;gn[cellN(s)].push_back(s);}for(int i:te)eAdd(i);};
      mv(dx,dy);double ch=cost(set)-before;if(ch>0&&g.d()>=exp(-ch/t))mv(-dx,-dy);
    }
  }
};
int main(int c,char**v){ifstream f(v[1]);int nt,np,nc,nr;f>>N>>F>>E>>B>>nt>>np>>nc>>nr;X.resize(N);Y=R=X;for(int i=0;i<N;i++)f>>X[i]>>Y[i]>>R[i];ed.resize(E);at.resize(N);ta.resize(N);
  for(int i=0;i<E;i++){auto&e=ed[i];f>>e.a>>e.b>>e.dx>>e.dy>>e.want>>e.need[0]>>e.need[1]>>e.need[2];e.need[3]=0;e.rail=i>=B;at[e.a].push_back(i);at[e.b].push_back(i);}
  tu.resize(nt);for(int i=0;i<nt;i++){auto&t=tu[i];f>>t.v>>t.e>>t.f>>t.w;ta[t.v].push_back(i);}for(int i=0;i<np;i++){uint64_t a,b;f>>a>>b;may.insert(a<<32|b);}
  city.resize(nc);for(auto&s:city)f>>s.x1>>s.y1>>s.x2>>s.y2>>s.hw;riv.resize(nr);for(auto&s:riv){f>>s.x1>>s.y1>>s.x2>>s.y2>>s.r;s.hw=0;}
  if(c>8){ifstream q(v[8]);double a,b;for(int i=0;i<N;i++){q>>a>>b;if(i<F){X[i]=a;Y[i]=b;}}}
  for(int i=0;i<F;i++){X[i]=round(X[i]/PITCH)*PITCH;Y[i]=round(Y[i]/PITCH)*PITCH;}HX=X;HY=Y;
  int sweeps=atoi(v[3]),moves=atoi(v[4]),th=atoi(v[5]);double hot=c>6?atof(v[6]):7,cold=.07;const double T=560;Rng g{(uint64_t)(c>7?atoi(v[7]):1)};vector<int>an(N),ae(E),ac(nc),ar(nr);iota(an.begin(),an.end(),0);iota(ae.begin(),ae.end(),0);iota(ac.begin(),ac.end(),0);iota(ar.begin(),ar.end(),0);
  auto t0=chrono::steady_clock::now();
  auto report=[&](const char*w){int bent=0,wrong=0,close=0,riverBad=0,nn=0;double L=0;unordered_map<long,vector<int>>ge,gn;auto key=[](double x,double y){return (long)floor(x/60)*100000+(long)floor(y/60);};
    for(int i=0;i<N;i++)gn[key(X[i],Y[i])].push_back(i);
    for(int i=0;i<E;i++){auto&e=ed[i];double dx=fabs(X[e.a]-X[e.b]),dy=fabs(Y[e.a]-Y[e.b]);L+=hypot(dx,dy);if(min(min(dx,dy),fabs(dx-dy))>.1)bent++;int n[4]={0,0,0,0};for(auto&s:riv)if(cross(X[e.a],Y[e.a],X[e.b],Y[e.b],s.x1,s.y1,s.x2,s.y2))n[s.r]++;for(int k=0;k<3;k++)riverBad+=n[k]!=e.need[k];
      for(double a=min(X[e.a],X[e.b]);a<max(X[e.a],X[e.b])+60;a+=60)for(double b=min(Y[e.a],Y[e.b]);b<max(Y[e.a],Y[e.b])+60;b+=60)ge[key(a,b)].push_back(i);}
    set<pair<int,int>>done;for(auto&[k,l]:ge){for(size_t p=0;p<l.size();p++)for(size_t q=0;q<p;q++){int i=min(l[p],l[q]),j=max(l[p],l[q]);auto&a=ed[i],&b=ed[j];if(a.a==b.a||a.a==b.b||a.b==b.a||a.b==b.b||may.count((uint64_t)i<<32|j))continue;if(cross(X[a.a],Y[a.a],X[a.b],Y[a.b],X[b.a],Y[b.a],X[b.b],Y[b.b])&&done.insert({i,j}).second)wrong++;}
      }
    set<pair<int,int>>cl;for(auto&[k,l]:ge)for(int dx=-1;dx<=1;dx++)for(int dy=-1;dy<=1;dy++){auto it=gn.find(k+dx*100000L+dy);if(it!=gn.end())for(int w:it->second)for(int i:l)if(ed[i].a!=w&&ed[i].b!=w&&dist(X[w],Y[w],X[ed[i].a],Y[ed[i].a],X[ed[i].b],Y[ed[i].b])<R[w]+6)cl.insert({w,i});}
    for(int i=0;i<F;i++){double b=1e9;long k=key(X[i],Y[i]);for(int dx=-1;dx<=1;dx++)for(int dy=-1;dy<=1;dy++){auto it=gn.find(k+dx*100000L+dy);if(it!=gn.end())for(int w:it->second)if(w!=i)b=min(b,hypot(X[i]-X[w],Y[i]-Y[w]));}nn+=b<16&&R[i]>1;}
    printf("%s: schief %d von %d, falsche Kreuzung %zu, Linie an fremder Haltestelle %zu, Haltestellen zu nah %d, falsches Ufer %d, mittlere Länge %.0f, %.0f s\n",w,bent,E,done.size(),cl.size(),nn,riverBad,L/E,chrono::duration<double>(chrono::steady_clock::now()-t0).count());fflush(stdout);};
  report("Start");
  for(int s=0;s<sweeps;s++){double T0=hot*pow(cold/hot,(double)s/sweeps),T1=hot*pow(cold/hot,(s+1.)/sweeps),st=s<sweeps*.4?1:s<sweeps*.7?2:4,ox=-g.d()*T,oy=-g.d()*T;
    double mx=*min_element(X.begin(),X.end()),my=*min_element(Y.begin(),Y.end()),bx=*max_element(X.begin(),X.end()),by=*max_element(Y.begin(),Y.end());
    for(int col=0;col<4;col++){vector<pair<double,double>>ts;for(int i=col&1;mx+ox+i*T<bx+1;i+=2)for(int j=col>>1;my+oy+j*T<by+1;j+=2)ts.push_back({mx+ox+i*T,my+oy+j*T});
      vector<Local>ls(ts.size());atomic<int>k{0};uint64_t base=g.u();vector<thread>p;for(int t=0;t<th;t++)p.emplace_back([&]{int i;while((i=k++)<(int)ts.size())ls[i].run(ts[i].first,ts[i].second,T,moves,T0,T1,st,base*1000+i,an,ae,ac,ar);});for(auto&t:p)t.join();
      for(auto&l:ls)for(int i:l.fre){X[l.nodes[i]]=l.x[i];Y[l.nodes[i]]=l.y[i];}}
    if(s%6==5||s==sweeps-1)report(("Runde "+to_string(s+1)).c_str());}
  // Repair: only the places that still have a conflict, and what is around them, move again.
  int repair=c>9?atoi(v[9]):0;
  auto conflicts=[&](vector<char>&m){m.assign(N,0);int n=0;auto hit=[&](int a){if(a<F&&!m[a]){m[a]=1;n++;}};unordered_map<long,vector<int>>gn;auto key=[](double x,double y){return (long)floor(x/60)*100000+(long)floor(y/60);};for(int i=0;i<N;i++)gn[key(X[i],Y[i])].push_back(i);
    for(int i=0;i<F;i++){for(auto&s:riv)if(dist(X[i],Y[i],s.x1,s.y1,s.x2,s.y2)<R[i]+(s.r==0?13.5:7))hit(i);long k=key(X[i],Y[i]);for(int dx=-1;dx<=1;dx++)for(int dy=-1;dy<=1;dy++){auto it=gn.find(k+dx*100000L+dy);if(it!=gn.end())for(int w:it->second)if(w!=i&&R[i]>1&&R[w]>1&&hypot(X[i]-X[w],Y[i]-Y[w])<16)hit(i);}}
    for(int e=0;e<E;e++){auto&d=ed[e];double x0=min(X[d.a],X[d.b]),x1=max(X[d.a],X[d.b]),y0=min(Y[d.a],Y[d.b]),y1=max(Y[d.a],Y[d.b]);
      int q[4]={0,0,0,0};for(auto&s:riv)if(cross(X[d.a],Y[d.a],X[d.b],Y[d.b],s.x1,s.y1,s.x2,s.y2))q[s.r]++;for(int k=0;k<3;k++)if(q[k]!=d.need[k]){hit(d.a);hit(d.b);}
      for(long gx=floor(x0/60)-1;gx<=floor(x1/60)+1;gx++)for(long gy=floor(y0/60)-1;gy<=floor(y1/60)+1;gy++){auto it=gn.find(gx*100000+gy);if(it!=gn.end())for(int w:it->second)if(w!=d.a&&w!=d.b&&R[w]>1&&dist(X[w],Y[w],X[d.a],Y[d.a],X[d.b],Y[d.b])<R[w]+(d.rail?5:3)){hit(w);hit(d.a);hit(d.b);}}}
    return n;};
  for(int s=0;s<repair;s++){vector<char>m;int n=conflicts(m);if(s%4==0){printf("Reparatur %d: %d Punkte\n",s,n);fflush(stdout);}if(!n)break;double rad=110+60*(s%4);vector<char>z(N,0);vector<int>bad;for(int i=0;i<F;i++)if(m[i])bad.push_back(i);for(int i=0;i<F;i++)for(int b:bad)if(fabs(X[i]-X[b])<rad&&fabs(Y[i]-Y[b])<rad){z[i]=1;break;}
    onlyThese=z;double h0=2.5+1.5*(s%4),ox=-g.d()*T,oy=-g.d()*T,mx=*min_element(X.begin(),X.end()),my=*min_element(Y.begin(),Y.end()),bx=*max_element(X.begin(),X.end()),by=*max_element(Y.begin(),Y.end());
    for(int col=0;col<4;col++){vector<pair<double,double>>ts;for(int i=col&1;mx+ox+i*T<bx+1;i+=2)for(int j=col>>1;my+oy+j*T<by+1;j+=2)ts.push_back({mx+ox+i*T,my+oy+j*T});vector<Local>ls(ts.size());atomic<int>k{0};uint64_t base=g.u();vector<thread>p;for(int t=0;t<th;t++)p.emplace_back([&]{int i;while((i=k++)<(int)ts.size())ls[i].run(ts[i].first,ts[i].second,T,moves*4,h0,.07,5,base*1000+i,an,ae,ac,ar);});for(auto&t:p)t.join();
      for(auto&l:ls)for(int i:l.fre){X[l.nodes[i]]=l.x[i];Y[l.nodes[i]]=l.y[i];}}}
  if(repair)report("Ende");
  ofstream o(v[2]);for(int i=0;i<N;i++)o<<X[i]<<" "<<Y[i]<<"\n";}
