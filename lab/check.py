import sys,time,math; sys.path.insert(0,'engine')
import fdco,modelo,extras
from datetime import datetime,timezone
now=datetime.now(timezone.utc)
E=[]
for lg in fdco.CODES:
    t=time.time();rows,cur=fdco.download(lg,now)
    R=[{'d':r['d'].toordinal(),'s':r['yr'],'h':r['h'],'a':r['a'],'g':r['g'],'sot':r['sot'],'od':r['od']} for r in rows]
    b=modelo.backtest(R,1);E+=b;print(lg,len(rows),cur,len(b),round(time.time()-t,1),'s')
c0=modelo.learn([e for e in E if e['s']==1]);print('calibración temporada pasada',c0,'todo',modelo.learn(E))
for s in(1,2): print(s,modelo.versus([e for e in E if e['s']==s],c0))
def bl(p,y): return -math.log(max(1e-6,p if y else 1-p))
for met,line in(('c',8.5),('c',9.5),('c',10.5),('t',3.5),('t',4.5)):
    L=[]
    for lg in fdco.CODES:
        rows,cur=fdco.download(lg,now)
        for r in rows: r['_h'],r['_a']=r['h'],r['a']
        for i in range(len(rows)-cur+40,len(rows)):
            m=rows[i];pr=[r for r in rows[:i] if r['d']<m['d']];rec=pr[-400:]
            mh,ma=(sum(r[met][k] for r in rec)/len(rec) for k in(0,1));h,a=fdco.team_stats(pr,met,m['h'],mh,ma),fdco.team_stats(pr,met,m['a'],mh,ma)
            if h and a: L.append((extras.nb_over(mh*h[0]*a[1]+ma*a[0]*h[1],line,fdco.VR[met]),extras.nb_over(mh+ma,line,fdco.VR[met]),sum(m[met])>line))
    n=len(L);print(met,line,n,'modelo',round(sum(bl(x[0],x[2]) for x in L)/n,4),'media liga',round(sum(bl(x[1],x[2]) for x in L)/n,4),'dice',round(sum(x[0] for x in L)/n,3),'pasa',round(sum(x[2] for x in L)/n,3))
    q=sorted(L);k=n//4;print('   cuartos dice/pasa',[(round(sum(x[0] for x in q[j*k:(j+1)*k])/k,2),round(sum(x[2] for x in q[j*k:(j+1)*k])/k,2)) for j in range(4)])
