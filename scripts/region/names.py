# 3. Full names; match stops with the Vienna map and with the railway stations.
import os;ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))+'/'
import pickle,collections,math,sys,re,json,heapq,time
import numpy as np
from scipy.spatial import cKDTree
S=sys.argv[1];R=ROOT+'src/data/';J=lambda f:json.load(open(R+f))
K=math.cos(math.radians(47.95))*111320;flat=lambda lo,la:(lo*K,-la*110574)
g=pickle.load(open(S+'/graph.pkl','rb'));A=pickle.load(open(S+'/all.pkl','rb'));evu=pickle.load(open(S+'/evu.pkl','rb'))
IN={'an der':'Donau Ybbs Thaya Triesting Erlauf Leitha Enns Melk March Traisen Zaya Pielach Fischa Schmida Wulka Schwarza Perschling Rabnitz Raab Pinka Gölsen Sierning Rax Wild Jeßnitz Leys Ysper Piesting Lafnitz Url Pulkau Lainsitz Feistritz Kleinen_Erlauf Warth'.split(),
 'am':'Wechsel Steinfeld Stfd Kamp Schneeberg Gebirge Geb. Wagram Ostrong Leithagebirge Leithageb. Leithaberge Moos See Forst Hornerwald Schöpfl Kleebühel Semmering Jauerling Manhartsberg Zicksee Walde Berg Sonntagberg Ötscher'.split(),
 'im':'Wienerwald Yspertal Tullnerfeld Marchfeld Straßertale Straßertal Waldviertel Weinviertel Burgenland Burgenl. Bgld. Bgld Pulkautal Kamptal Piestingtal Felde Thale Tale Mühltal'.split()}
LONG={'Stfd':'Steinfeld','Geb.':'Gebirge','Leithageb.':'Leithagebirge','Bgld.':'Burgenland','Bgld':'Burgenland','Burgenl.':'Burgenland'}
NOPLACE=re.compile(r'^(HAK|HTL|EKZ|B\d+|[A-Z]\d+|\d|P\+R|Schule|Volks|Bahnhof|Bhf|Ort|Kirche|Haupt|Gymn|SPZ|REWE|WALTER|Zentrum|Post|Rathaus|Land|Feuer|Gemeinde|.*(gasse|straße|platz|str\.|weg|g\.)$)')
SPECIAL={'Neusiedl/See Pannonia Shop. P.':'Neusiedl am See Pannonia Shopping Park','Bodensdorf/Wieselb. Landesstr.':'Bodensdorf bei Wieselburg Landesstraße','Marbach an der kl. Erlauf Nord':'Marbach an der Kleinen Erlauf Nord','Kleinpertholz/He Tagesheimst.':'Kleinpertholz bei Heidenreichstein Tagesheimstätte','Zwettl Weitraer Str./Hochbeh.':'Zwettl Weitraer Straße/Hochbehälter','Kirchstetten/Neul. Bahnbrücke':'Kirchstetten bei Neulengbach Bahnbrücke','Grünbach/Freist. B38/Abzw. Ort':'Grünbach bei Freistadt B38/Abzweigung Ort','Bratislava aut.st. Nivy':'Bratislava autobusová stanica Nivy','Bratislava Einsteinova ul.':'Bratislava Einsteinova ulica'}
def full(n):
    if n in SPECIAL: return SPECIAL[n]
    n=n.replace('/Stfd.','/Stfd').replace('Dobermannsdf.','Dobermannsdorfer').replace('Mannersdf.','Mannersdorfer').replace('am Geb.','am Gebirge').replace('Kath.','Katholische')
    m=re.match(r'^((?:St\. |Bad |Groß |Maria |Ober |Unter |Markt |Deutsch )?[^\s/]+)/(Bucklige Welt|Großen Krems|[^\s/]+)(?=\s|$)',n)
    if m and not NOPLACE.match(m[2]):
        a,s=m[1],m[2];rest=n[m.end():]
        if s=='Bucklige Welt': t=a+' in der Buckligen Welt'
        elif s=='Großen Krems': t=a+' an der Großen Krems'
        elif s=='Wachau': t=a+' in der Wachau'
        else:
            for art,l in IN.items():
                if s in l: t=f'{a} {art} {LONG.get(s,s)}';break
            else: t=f'{a} bei {s}'
        n=t+rest
    for p,q in ((r'\bb\. M\.','bei Mistelbach'),(r'\bAbzw\.','Abzweigung'),(r'\bHbf\.?(?=\W|$)','Hauptbahnhof'),(r'\bPersonenbhf\.','Personenbahnhof'),(r'\bBhf\.?(?=\W|$)','Bahnhof'),(r'\bBf\.?(?=\W|$)','Bahnhof'),(r'hptstr\.','hauptstraße'),(r'([a-zäöüß])str\.','\\1straße'),(r'\bStr\.','Straße'),(r'-Str\.','-Straße'),
                (r'([a-zäöüß]{3})g\.(?=\W|$)','\\1gasse'),(r'([a-zäöüß]{3})pl\.(?=\W|$)','\\1platz'),(r'\bPl\.','Platz'),(r'\bG\.(?=\s|$)','Gasse'),(r'([Ss])dlg\.','\\1iedlung'),(r'\bOb\.','Obere'),(r'\bUnt?\.','Untere'),(r'\bGh\.','Gasthaus'),(r'\bFa\.','Firma'),(r'\bWr\.','Wiener'),(r'\bNeunk\.','Neunkirchner'),(r'\bb\.','bei'),(r'\ba\. ?d\.','an der'),(r'\bSeniorenz\.','Seniorenzentrum'),(r'\bzentr\.','zentrum'),(r'Leithageb\.','Leithagebirge'),(r'/Stfd\.?',' am Steinfeld'),(r'P\+R','Park-and-Ride'),(r'Burgenl\.|Bgld\.?','Burgenland')):
        n=re.sub(p,q,n)
    for p,q in ((r'\bAbzw\b','Abzweigung'),(r'\bGh\b','Gasthaus'),(r'\bKrzg\b\.?','Kreuzung'),(r'\bVS\b','Volksschule'),(r'\bNMS\b','Neue Mittelschule'),(r'\bBH\b','Bezirkshauptmannschaft'),(r'\bEKZ\b','Einkaufszentrum'),(r'\bIZ\b','Industriezentrum'),
                (r'\bLBS\b','Landesberufsschule'),(r'\bLFS\b','Landwirtschaftliche Fachschule'),(r'\(Stmk\)','(Steiermark)'),(r'\bhl\.? st\b\.?','hlavná stanica'),(r'^St Johann(/| bei )Grafenwörth','St. Johann bei Grafenwörth'),(r'\bSt (?=Margareten)','St. ')):
        n=re.sub(p,q,n)
    return re.sub(r'\s+',' ',n).strip()
at=collections.defaultdict(list)
for n,p in zip(g['names'],g['P']): at[full(n)].append((p[0],-p[1]))
raw={full(n):n for n in g['names']};print('Namen',len(set(g['names'])),'→',len(at))
E=collections.Counter()
for (a,b),n in g['E'].items():
    a,b=sorted((full(a),full(b)))
    if a!=b: E[a,b]+=n
pos={n:tuple(np.mean(p,0)) for n,p in at.items()}
print('noch gekürzt',(lambda l:(len(l),l[:60]))([n for n in pos if re.search(r'[A-Za-zäöüß]{1,6}\.(?!-)',re.sub(r'\bSt\.|\bDr\.|\bIng\.|\b[A-Z]\.|Nr\.|\bv\.','',n))]))
# --- city
fn=J('full-names.json');vb=J('extensions/vienna-buses.json');vt=J('extensions/vienna-trams.json');vn=J('networks/vienna.json');o=J('networks/ostregion.json')
reached={s for r in vb['routes'] for s in r['stopIds']};city={}
for s in vn['stops']+vt['stops']+vb['stops']:
    if 'at-vienna' in s['regionIds'] or s['id'] in reached: city[s['id']]=fn.get(s['name'],s['name'])
def key(s): return re.sub(r'[^a-zäöüß0-9]','',re.sub(r'straße','str',re.sub(r'gasse','g',re.sub('^wien ','',s.lower()))).replace('bahnhof',''))
by=collections.defaultdict(list)
for i,n in city.items(): by[key(n)].append(i)
ALIAS={'Wien Hauptbahnhof':'Südtiroler Platz-Hauptbahnhof','Wien Hauptbahnhof Süd':'Südtiroler Platz-Hauptbahnhof','Wien Oberlaa U':'Oberlaa','Wien Morzinplatz':'Schwedenplatz','Wien Hotel NH Danube City':'Kaisermühlen-VIC'}
same={}
for n in pos:
    if n in ALIAS: same[n]=next(i for i,m in city.items() if key(m)==key(ALIAS[n]))
    elif (n.startswith('Wien ') or re.match(r'Schwechat|Gerasdorf Bahnhof|Groß-Enzersdorf|Kledering|Vösendorf-Sieb|Johann-Strauß',n)) and key(n) in by: same[n]=by[key(n)][0]
# --- stations
nm={s['id']:fn.get(s['name'],s['name']) for s in o['stops']};trains={r['id']:r for r in o['routes'] if r['mode']=='rail'}
pk=lambda s:re.sub(r'[^a-zäöüß]','',re.sub(r'\(.*\)| (an|am|im|bei|in) (der |dem )?(?=[A-ZÄÖÜ])','',s).lower().replace('hauptbahnhof','hbf').replace('bahnhof','').replace('haltestelle',''))
st=collections.defaultdict(list)
for n,la,lo in evu['stops'].values(): st[pk(full(n))].append(flat(lo,la))
for n,lo,la in A['stops'].values(): st[pk(full(n))].append(flat(lo,la))
FIX={'Baumgarten (Burgenland)':(16.5177,47.7278),'Buchberg am Kamp':(15.6385,48.5095),'Gaflenz':(14.7236,47.8938),'Hainburg an der Donau Ungartor':(16.9481,48.1484),'Katzelsdorf':(16.2667,47.7928),'Mitterbach':(15.2969,47.8129),'Rabenstein':(15.4661,48.0683),'Sopron pályaudvar':(16.5872,47.678),'Oberland (Oberösterreich)':(14.74464,47.90222),'Siebenhirten (Niederösterreich)':(16.5321,48.61103),'Breitensee (Niederösterreich)':(16.87865,48.25486)}
rail=sorted({s for r in trains.values() for s in r['stopIds']});outer=[i for i in rail if i not in city];sp={};lost=[]
short=lambda s:re.sub(r'^(Waidhofen|Baden|Wien) |an der |am |bei .*','',s)
for i in outer:
    n=nm[i]
    if n in FIX: sp[i]=flat(*FIX[n]);continue
    for k in (pk(n),pk(re.sub(r' (an|am|im|bei) .*','',n)),pk(n.split('-')[0]),pk('Wiener Lokalbahn '+n)):
        if k in st: sp[i]=st[k][0];break
    else: lost.append(n)
print('Bahnhöfe außerhalb',len(outer),'ohne Lage',lost)
names=list(pos);T=cKDTree([pos[n] for n in names]);label={};taken={}
for i in sorted(sp,key=lambda i:nm[i]):
    c=[]
    for j in T.query_ball_point(sp[i],420):
        n=names[j]; d=math.dist(pos[n],sp[i])
        if n in same or n in taken: continue
        a,b=pk(n),pk(nm[i])
        if a==b or ('ahnhof' in n and (a.startswith(b[:7]) or b.startswith(a[:7]))) or (d<120 and 'ahnhof' in n): c.append((d,n))
    if c: label[i]=min(c)[1];taken[label[i]]=i
print('mit Bus zusammengelegt',len(label))
pickle.dump(dict(pos=pos,E=E,same=same,sp=sp,label=label,nm=nm,city=city,full={v:k for k,v in raw.items()}),open(S+'/prep.pkl','wb'))
D=collections.defaultdict(list)
for i in sp: D[label.get(i,nm[i])].append(i)
print('doppelt',[k for k,v in D.items() if len(v)>1],'Station heißt wie Bushalt',[nm[i] for i in sp if i not in label and nm[i] in pos])

json.dump({s[0]:full(s[0]) for s in A['stops'].values()},open(S+'/fullnames.json','w'),ensure_ascii=False)
