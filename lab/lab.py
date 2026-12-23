import csv, io, urllib.request, math, sys, itertools, time
from datetime import datetime
from multiprocessing import Pool
import numpy as np
CODES={'EN':'E0','EN2':'E1','ES':'SP1','DE':'D1','IT':'I1','FR':'F1','NL':'N1','PT':'P1'}
SE=['2122','2223','2324','2425','2526','2627']
def num(r,k):
    try: return float(r[k])
    except Exception: return None
def load(lg):
    out=[]
    for si,s in enumerate(SE):
        try:
            t=urllib.request.urlopen(urllib.request.Request(f'https://www.football-data.co.uk/mmz4281/{s}/{CODES[lg]}.csv',headers={'User-Agent':'Mozilla/5.0'}),timeout=60).read().decode('utf-8','ignore')
        except Exception as e:
            print('fallo',lg,s,e); continue
        for r in csv.DictReader(io.StringIO(t.lstrip('\ufeff'))):
            d=None
            for f in('%d/%m/%Y','%d/%m/%y'):
                try: d=datetime.strptime((r.get('Date')or'').strip(),f);break
                except Exception: pass
            g=(num(r,'FTHG'),num(r,'FTAG'))
            if not d or None in g: continue
            def od(*ks):
                v=[num(r,k) for k in ks]; return v if all(x and x>1 for x in v) else None
            def pr(a,b):
                v=(num(r,a),num(r,b)); return v if None not in v else None
            y=[num(r,k) for k in('HY','AY','HR','AR')]
            out.append(dict(s=si,d=d.toordinal(),h=r['HomeTeam'],a=r['AwayTeam'],g=g,sot=pr('HST','AST'),c=pr('HC','AC'),
              t=(y[0]+(y[2]or 0),y[1]+(y[3]or 0)) if None not in y[:2] else None,
              avg=od('AvgH','AvgD','AvgA'),b=od('B365H','B365D','B365A'),cl=od('AvgCH','AvgCD','AvgCA'),mx=od('MaxH','MaxD','MaxA'),
              ou=od('Avg>2.5','Avg<2.5'),oub=od('B365>2.5','B365<2.5')))
    out.sort(key=lambda x:x['d']); return out
F=np.array([math.factorial(k) for k in range(11)],float); K=np.arange(11)
I,J=np.meshgrid(K,K,indexing='ij')
def probs(lh,la,rho=-.05):
    P=np.outer(np.exp(-lh)*lh**K/F,np.exp(-la)*la**K/F)
    P[0,0]*=1-lh*la*rho;P[0,1]*=1+lh*rho;P[1,0]*=1+la*rho;P[1,1]*=1-rho;P/=P.sum()
    return [P[I>J].sum(),P[I==J].sum(),P[I<J].sum(),P[I+J>2.5].sum(),P[1:,1:].sum()]
def run(args):
    lg,ms,cfg=args
    hl,prior,beta,hist,newp=cfg['hl'],cfg['prior'],cfg['beta'],cfg['hist'],cfg['newp']
    T={t:i for i,t in enumerate(sorted({m['h'] for m in ms}|{m['a'] for m in ms}))};n=len(T)
    h=np.array([T[m['h']] for m in ms]);a=np.array([T[m['a']] for m in ms]);d=np.array([m['d'] for m in ms]);s=np.array([m['s'] for m in ms])
    gh=np.array([m['g'][0] for m in ms]);ga=np.array([m['g'][1] for m in ms])
    sh=np.array([m['sot'][0] if m['sot'] else np.nan for m in ms]);sa=np.array([m['sot'][1] if m['sot'] else np.nan for m in ms])
    out=[]
    att=np.ones(n);df=np.ones(n)
    for day in np.unique(d[s>=2]):
        cur=s[d==day][0]
        tr=(d<day)&((s==cur) if not hist else (d>=day-800))
        if ((d<day)&(s==cur)).sum()<50: continue
        w=.5**((day-d[tr])/hl);H=h[tr];A=a[tr];yh=gh[tr].copy();ya=ga[tr].copy()
        if beta:
            ok=~np.isnan(sh[tr])
            ch=(w*yh)[ok].sum()/(w*sh[tr])[ok].sum() if ok.any() else 0;ca=(w*ya)[ok].sum()/(w*sa[tr])[ok].sum() if ok.any() else 0
            yh[ok]=(1-beta)*yh[ok]+beta*ch*sh[tr][ok];ya[ok]=(1-beta)*ya[ok]+beta*ca*sa[tr][ok]
        # equipos sin historial en la liga antes de esta temporada: previo más flojo
        m0a=np.ones(n);m0d=np.ones(n)
        if hist and newp:
            old=np.zeros(n,bool);pv=(s<cur)&(d>=day-800);old[h[pv]]=1;old[a[pv]]=1
            m0a[~old]=1-newp;m0d[~old]=1+newp
        att=np.ones(n);df=np.ones(n);act=np.zeros(n,bool);act[h[s==cur]]=1;act[a[s==cur]]=1
        for _ in range(25):
            mh=(w*yh).sum()/(w*att[H]*df[A]).sum();ma=(w*ya).sum()/(w*att[A]*df[H]).sum()
            na=prior*m0a+np.bincount(H,w*yh,n)+np.bincount(A,w*ya,n);da=prior+np.bincount(H,w*mh*df[A],n)+np.bincount(A,w*ma*df[H],n)
            att=na/da;att/=att[act].mean()
            nd=prior*m0d+np.bincount(H,w*ya,n)+np.bincount(A,w*yh,n);dd=prior+np.bincount(H,w*ma*att[A],n)+np.bincount(A,w*mh*att[H],n)
            df=nd/dd;df/=df[act].mean()
        for i in np.where(d==day)[0]:
            out.append((lg,i,s[i],*probs(mh*att[h[i]]*df[a[i]],ma*att[a[i]]*df[h[i]])))
    return out
def cal(p,T,b):
    q=p**T;q=q*np.array([1,math.exp(b),1]);return q/q.sum(1,keepdims=True)
def brier(p,o): return ((p-np.eye(3)[o])**2).sum(1).mean()
def ll(p,o): return -np.log(np.clip(p[np.arange(len(o)),o],1e-9,1)).mean()
def fitcal(p,o):
    return min(((ll(cal(p,T,b),o),T,b) for T in np.arange(.5,1.35,.05) for b in np.arange(-.2,.25,.05)))[1:]
def dev(od):
    q=1/np.array(od);return q/q.sum()
def bll(p,y): p=np.clip(p,1e-6,1-1e-6);return -(y*np.log(p)+(1-y)*np.log(1-p)).mean()
if __name__=='__main__':
    data={lg:load(lg) for lg in CODES}
    print({k:len(v) for k,v in data.items()},'con cuotas',sum(1 for v in data.values() for m in v if m['avg']))
    res={}
    cfgs={'ACTUAL':dict(hl=150,prior=1.5,beta=0,hist=False,newp=0)}
    for hl,prior,beta in [(150,1.5,0),(300,3,0),(300,6,0),(450,6,0),(300,3,.5),(300,6,.5),(450,3,.5),(450,6,.5),(300,3,.7),(300,6,.7),(450,6,.7),(450,10,.7),(200,6,.7),(600,6,.7)]:
        cfgs[f'hl{hl} pr{prior} b{beta}']=dict(hl=hl,prior=prior,beta=beta,hist=True,newp=.12)
    cfgs['hl300 pr6 b0.7 sin-ascenso']=dict(hl=300,prior=6,beta=.7,hist=True,newp=0)
    with Pool() as P:
        for nm,c in cfgs.items():
            t=time.time();R=[x for r in P.map(run,[(lg,ms,c) for lg,ms in data.items()]) for x in r]
            res[nm]=R
    keys=set.intersection(*[{(x[0],x[1]) for x in R} for R in res.values()])
    print('partidos comunes',len(keys))
    M={}
    print(f"{'config':32} | ajuste(23/24-24/25) ll | PRUEBA(25/26-26/27) brier  ll   T  b | o2.5 ll  btts ll")
    for nm,R in res.items():
        R=sorted(x for x in R if (x[0],x[1]) in keys)
        ms=[data[x[0]][x[1]] for x in R];s=np.array([x[2] for x in R]);p=np.array([x[3:6] for x in R]);o=np.array([0 if m['g'][0]>m['g'][1] else 1 if m['g'][0]==m['g'][1] else 2 for m in ms])
        ov=np.array([x[6] for x in R]);bt=np.array([x[7] for x in R]);yo=np.array([sum(m['g'])>2.5 for m in ms],float);yb=np.array([min(m['g'])>0 for m in ms],float)
        tr=s<4;te=~tr;T,b=fitcal(p[tr],o[tr]);q=cal(p,T,b)
        print(f'{nm:32} | {ll(q[tr],o[tr]):.4f} | {brier(q[te],o[te]):.4f} {ll(q[te],o[te]):.4f} {T:.2f} {b:+.2f} | {bll(ov[te],yo[te]):.4f} {bll(bt[te],yb[te]):.4f}')
        M[nm]=(q,ov,bt,ll(q[tr],o[tr]))
    print('n ajuste',tr.sum(),'n prueba',te.sum(),'base o2.5',round(bll(np.full(te.sum(),yo[tr].mean()),yo[te]),4),'base btts',round(bll(np.full(te.sum(),yb[tr].mean()),yb[te]),4))
    hasm=np.array([bool(m['avg'] and m['b']) for m in ms]);
    mk=np.array([dev(m['avg']) if m['avg'] else [1/3]*3 for m in ms]);cl=np.array([dev(m['cl']) if m['cl'] else [1/3]*3 for m in ms]);b365=np.array([dev(m['b']) if m['b'] else [1/3]*3 for m in ms])
    TR=tr&hasm;TE=te&hasm
    best=min((k for k in M if k!='ACTUAL'),key=lambda k:M[k][3]);print('MEJOR en ajuste:',best)
    hc=np.array([bool(m['cl']) for m in ms])
    print('mercado medio',round(brier(mk[TE],o[TE]),4),round(ll(mk[TE],o[TE]),4),'| una casa (B365)',round(brier(b365[TE],o[TE]),4),round(ll(b365[TE],o[TE]),4),'| cierre',round(brier(cl[TE&hc],o[TE&hc]),4),round(ll(cl[TE&hc],o[TE&hc]),4))
    B=np.array([m['b'] if m['b'] else [0,0,0] for m in ms]);
    def bets(p,mask,th,odds=B,lo=0,hi=99):
        e=p*odds;sel=(e>=1+th)&mask[:,None]&(odds>lo)&(odds<hi);w=np.eye(3)[o]*odds;n=sel.sum();r=(w[sel]-1)
        return f'n={n} acierto={100*(w[sel]>0).mean() if n else 0:.1f}% roi={100*r.mean() if n else 0:+.1f}% ±{100*r.std()/math.sqrt(max(n,1)) if n else 0:.1f}'
    for nm in('ACTUAL',best):
        q=M[nm][0]
        pool=lambda w,mm:(lambda z:z/z.sum(1,keepdims=True))(q**w*mm**(1-w))
        W=min(np.arange(0,1.01,.05),key=lambda w:ll(pool(w,b365)[TR],o[TR]))
        print('==',nm,'solo',round(brier(q[TE],o[TE]),4),round(ll(q[TE],o[TE]),4),'| peso óptimo modelo',round(W,2),'mezcla',round(brier(pool(W,b365)[TE],o[TE]),4),round(ll(pool(W,b365)[TE],o[TE]),4))
        for w in(0,.1,.2,.3,.5,.7,1): print('   peso',w,'ll ajuste',round(ll(pool(w,b365)[TR],o[TR]),4),'ll prueba',round(ll(pool(w,b365)[TE],o[TE]),4))
        for th in(.02,.05,.1,.2): print('   valor modelo solo >=',th,'ajuste',bets(q,TR,th),'| prueba',bets(q,TE,th))
        for th in(0,.02,.05): print('   valor mezcla',round(W,2),'>=',th,bets(pool(W,b365),TR,th),'| prueba',bets(pool(W,b365),TE,th))
        # valor contra la media del mercado
    for th in(0,.02,.04): print('valor: B365 paga más que lo justo según la media del mercado >=',th,'ajuste',bets(mk,TR,th),'| prueba',bets(mk,TE,th))
    # 2,5
    hou=np.array([bool(m['oub']) for m in ms]);po=np.array([dev(m['oub'])[0] if m['oub'] else .5 for m in ms]);OB=np.array([m['oub'] or [0,0] for m in ms])
    for nm in('ACTUAL',best):
        v=M[nm][1];lg=lambda x:np.log(np.clip(x,1e-6,1-1e-6)/(1-np.clip(x,1e-6,1-1e-6)));sg=lambda z:1/(1+np.exp(-z))
        a=TR&hou;b=TE&hou
        c=min(((bll(sg(k*lg(v[a])+z),yo[a]),k,z) for k in np.arange(.2,1.3,.1) for z in np.arange(-.3,.31,.05)))
        vc=sg(c[1]*lg(v)+c[2]);wb=min(np.arange(0,1.01,.05),key=lambda w:bll(sg(w*lg(vc[a])+(1-w)*lg(po[a])),yo[a]));
        print('o2.5',nm,'crudo',round(bll(v[b],yo[b]),4),'calibrado',round(bll(vc[b],yo[b]),4),'k,z',c[1:],'casa',round(bll(po[b],yo[b]),4),'peso',round(wb,2),'mezcla',round(bll(sg(wb*lg(vc[b])+(1-wb)*lg(po[b])),yo[b]),4))
        z=M[nm][2];c=min(((bll(sg(k*lg(z[tr])+zz),yb[tr]),k,zz) for k in np.arange(.1,1.3,.1) for zz in np.arange(-.3,.31,.05)));print('btts',nm,'crudo',round(bll(z[te],yb[te]),4),'calibrado',round(bll(sg(c[1]*lg(z[te])+c[2]),yb[te]),4),c[1:])
    # córners y tarjetas
    def nb(mean,line,vr):
        r=mean/(vr-1) if vr>1.001 else 1e6;p=1/vr;cdf=0
        for k in range(int(line)+1): cdf+=math.exp(math.lgamma(k+r)-math.lgamma(r)-math.lgamma(k+1)+r*math.log(p)+k*math.log(1-p)) if vr>1.001 else math.exp(-mean)*mean**k/math.factorial(k)
        return 1-cdf
    for met,line,vr in(('c',9.5,1.3),('t',4.5,1.2),('t',3.5,1.2)):
        rows=[]
        for lg,ms_ in data.items():
            H={};Lh=[];La=[]
            byd=itertools.groupby([m for m in ms_ if m[met]],key=lambda m:m['d'])
            for dd,gr in byd:
                gr=list(gr)
                if len(Lh)>200:
                    ah=np.mean(Lh[-700:]);aa=np.mean(La[-700:]);tot=ah+aa
                    for m in gr:
                        x,y=H.get(m['h'],[]),H.get(m['a'],[])
                        if len(x)<5 or len(y)<5: continue
                        f=lambda L,i,n,k:(sum(z[i] for z in L[-n:])+k)/(len(L[-n:])+k)
                        fr={}
                        for n,k in((10,3),(20,10),(30,20),(40,30)):
                            fr[(n,k)]=ah*f(x,0,n,k)*f(y,1,n,k)+aa*f(y,0,n,k)*f(x,1,n,k)
                        old=0
                        hh=lambda L,i:(sum(z[i+2] for z in L[-10:])+3*tot/2)/(len(L[-10:])+3)
                        old=(hh(x,0)+hh(y,1))/2+(hh(y,0)+hh(x,1))/2
                        rows.append((m['s'],sum(m[met]),tot,old,*fr.values()))
                for m in gr:
                    ah=np.mean(Lh[-700:]) if Lh else 5;aa=np.mean(La[-700:]) if La else 4
                    H.setdefault(m['h'],[]).append((m[met][0]/ah,m[met][1]/aa,*m[met]));H.setdefault(m['a'],[]).append((m[met][1]/aa,m[met][0]/ah,m[met][1],m[met][0]))
                    Lh.append(m[met][0]);La.append(m[met][1])
        A=np.array(rows);t=A[:,0]>=4;y=(A[:,1]>line).astype(float);nmz=['media liga','ACTUAL','10/3','20/10','30/20','40/30']
        print('--',met,line,'n',len(A),'prueba',t.sum(),'ocurre',round(y[t].mean(),3),'varianza/media',round(A[:,1].var()/A[:,1].mean(),2))
        for j,nm in enumerate(nmz):
            ps=np.array([nb(z,line,vr) for z in A[:,2+j]]);print('   ',nm,'ll',round(bll(ps[t],y[t]),4),'media predicha',round(ps[t].mean(),3),'rmse',round(math.sqrt(((A[t,2+j]-A[t,1])**2).mean()),4),'dispersión',round(ps[t].std(),3))
