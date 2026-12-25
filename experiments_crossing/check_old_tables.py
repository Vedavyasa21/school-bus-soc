"""Recomputes Tables 9-23 and the related sentences of Section 5 from the raw
result files and compares every cell with the paper.
usage: python check_old_tables.py <experiments_extra/results> <paper.docx>"""
import docx,csv,collections,math,numpy as np,re,sys
from scipy import stats
X=sys.argv[1]+"/"
d=docx.Document(sys.argv[2]); T=[[[c.text.strip() for c in r.cells] for r in t.rows] for t in d.tables]
rd=lambda f:list(csv.DictReader(open(X+f)))
bad=[];cnt=collections.Counter()
def eq(tab,lab,got,exp):
    cnt[tab]+=1
    g=got.replace("−","-").strip()
    if g!=exp: bad.append((tab,lab,got,exp))
up=lambda x,k:f"{math.floor(x*10**k+0.5+1e-7)/10**k:.{k}f}"   # half-up, from the exact value
f3=lambda x:up(x,3)
P={"FIFO":"FIFO","Fixed (sensor)":"FIXED-SENSOR","Fixed":"FIXED-SENSOR","Safety-Aware":"SAFETY-AWARE","SA (risk only, no aging)":"SA-RISK-ONLY","SA (risk only)":"SA-RISK-ONLY","SA (aging only, no risk)":"SA-AGING-ONLY","SA (aging only)":"SA-AGING-ONLY","Zone-FIFO":"ZONE-FIFO","EDF":"EDF","P-Zone":"P-ZONE-FIFO","P-EDF":"P-EDF","Zone-LIFO":"ZONE-LIFO","Global-LIFO":"GLOBAL-LIFO","Drop-Expired":"DROP-EXPIRED","Bounded-Q4 (K=4)":"BOUNDED-Q4","Latest-Slot (K=1)":"LATEST-SLOT"}
G=collections.defaultdict(list)
for r in rd("sweep_ext.csv"):
    if int(r["seed"])<=100: G[r["mode"],int(r["load"]),r["policy"]].append({k:(float(v) if k not in("mode","policy") else v) for k,v in r.items()})
for v in G.values(): v.sort(key=lambda r:r["seed"])
R4=collections.defaultdict(list); S24={}
for r in rd("sweep_all.csv"):
    q={k:(float(v) if k not in("mode","policy") else v) for k,v in r.items()}
    if q["seed"]==2024: S24[r["mode"],int(q["load"]),r["policy"]]=q
    elif q["seed"]<=100: R4[r["mode"],int(q["load"]),r["policy"]].append(q)
def ratio(m,l,p,z="crit"): return np.array([r[z+"_miss"]/r[z+"_n"] for r in G[m,l,p]])
def ci(a): return stats.t.ppf(.975,len(a)-1)*a.std(ddof=1)/math.sqrt(len(a))
allm=lambda rs:np.array([(r["crit_miss"]+r["warn_miss"]+r["safe_miss"]) for r in rs])
# T14
for r in T[13][1:]:
    l=int(r[0][:-1])
    a=R4["RAW_40",l,"P-EDF"]; b=G["LONG_RAW",l,"P-EDF"]; c=G["LONG_REFRAC25",l,"P-EDF"]
    eq(14,l,r[1],f'{np.mean([x["rho"] for x in a]):.2f}'); eq(14,l,r[2],f"{(allm(a)==0).sum()}/100")
    eq(14,l,r[3],f'{np.mean([x["rho"] for x in b]):.2f}'); eq(14,l,r[4],f"{(allm(b)==0).sum()}/100")
    eq(14,l,r[5],f'{np.mean([x["rho"] for x in c]):.2f}')
    eq(14,l,r[6]," / ".join(f'{sum(x["crit_miss"]==0 for x in G["LONG_REFRAC25",l,p])}/100' for p in("ZONE-FIFO","SAFETY-AWARE")))
    eq(14,l,r[7],f"{(allm(c)==0).sum()}/100")
for r in T[14][1:]:
    for l,v in zip((100,125,150,200,300,400),r[1:]):
        a=ratio("LONG_RAW",l,P[r[0]]); eq(15,(r[0],l),v,f"{a.mean():.3f} ± {ci(a):.3f}")
def lat(l,p):
    g=G["LONG_RAW",l,p]; return np.mean([x["crit_sum"]/(x["crit_n"]-x["crit_drop"]) for x in g])
for r in T[15][1:]:
    p=P[r[0]]; g=G["LONG_RAW",100,p]
    ex=[ratio("LONG_RAW",100,p).mean(),ratio("LONG_RAW",100,p,"warn").mean(),np.mean(allm(g)/1000)]
    for v,e in zip(r[1:4],ex): eq(16,r[0],v,f3(e))
    eq(16,r[0]+" max",r[4],f'{max(x["crit_max"] for x in g):.0f}')
    for v,z in zip(r[5:8],("crit","warn","safe")): eq(16,r[0]+z,v,f3(ratio("LONG_RAW",400,p,z).mean()))
    eq(16,r[0]+" lat",r[8],f"{lat(400,p):.1f}")
for r in T[16][1:]:
    p=P[r[0]]
    for l,v in zip((100,150,200,400),r[1:5]): eq(17,(r[0],l),v,f3(ratio("LONG_RAW",l,p).mean()))
    g=G["LONG_RAW",400,p]
    eq(17,r[0]+" drop",r[5],f3(np.mean([x["crit_drop"]/x["crit_n"] for x in g])))
    eq(17,r[0]+" late",r[6],f3(np.mean([(x["crit_miss"]-x["crit_drop"])/(x["crit_n"]-x["crit_drop"]) for x in g])))
    eq(17,r[0]+" lat",r[7],f"{lat(400,p):.1f}")
for r,m in zip(T[17][1:],("LONG_RAW","LONG_COAL","LONG_REFRAC25","LONG_LATEST25")):
    g=G[m,400,"FIFO"]; eq(18,m,r[1],f'{np.mean([x["rho"] for x in g]):.2f}'); eq(18,m,r[2],f'{np.mean([x["crit_n"] for x in g]):.1f}')
    for v,p in zip(r[4:],("FIFO","EDF","SAFETY-AWARE","ZONE-FIFO","P-ZONE-FIFO","ZONE-LIFO","DROP-EXPIRED")): eq(18,(m,p),v,f3(ratio(m,400,p).mean()))
C=[("SAFETY-AWARE","FIFO"),("SAFETY-AWARE","FIXED-SENSOR"),("SAFETY-AWARE","ZONE-FIFO"),("P-ZONE-FIFO","SAFETY-AWARE"),("DROP-EXPIRED","ZONE-FIFO")]
L=[int(r[0][:-1]) for r in T[18][1:]]; pv={};df={}
for l in L:
    for c in C:
        x=ratio("LONG_RAW",l,c[0])-ratio("LONG_RAW",l,c[1]); df[l,c]=x; nz=x[x!=0]
        if len(nz)==0: pv[l,c]=1.0
        else:
            pv[l,c]=stats.wilcoxon(x).pvalue   # 100 pairs: normal approximation
s=sorted(pv,key=pv.get); h={};m=0
for i,k in enumerate(s): m=max(m,min(1,(len(s)-i)*pv[k])); h[k]=m
SUP=str.maketrans("-0123456789","⁻⁰¹²³⁴⁵⁶⁷⁸⁹")
def fp(p):
    if p<1e-15: return "<10⁻¹⁵"
    if p>=.001: return f"{p:.3f}"
    a,b=f"{p:.1e}".split("e"); return a+"×10"+str(int(b)).translate(SUP)
for r,l in zip(T[18][1:],L):
    for v,c in zip(r[1:],C):
        x=df[l,c]; k=4 if l==75 else 3; mean=x.mean(); e=f"{mean:+.{k}f} ± {(ci(x) if x.std() else 0):.{k}f} ({fp(h[l,c])})"; eq(19,(l,c),v,e)
E=collections.defaultdict(list)
for r in rd("episode_metrics.csv"):
    if r["load"]=="400" and int(r["seed"])<=100: E[r["mode"],r["policy"]].append([float(r[k]) for k in("ep_total","ep_covered","ep_within40_t0","ep_delay_sum")])
def em(m,p):
    a=np.array(E[m,p]); s=a.sum(0); return s[1]/s[0],s[2]/s[0],s[3]/s[1]   # pooled over all episodes
for r in T[19][1:]:
    p=P[r[0]]; a=em("LONG_RAW",p);b=em("LONG_REFRAC25",p);c=em("LONG_LATEST25",p)
    eq(20,r[0]+" cov",r[1],f3(a[0])); eq(20,r[0]+" 40",r[2],f3(a[1])); eq(20,r[0]+" dly",r[3],f"{a[2]:.1f}")
    eq(20,r[0]+" rcov",r[4],f3(b[0])); eq(20,r[0]+" rdly",r[5],f"{b[2]:.1f}"); eq(20,r[0]+" lcov",r[6],f3(c[0])); eq(20,r[0]+" ldly",r[7],f"{c[2]:.1f}")
# T10
fus={}
for f,sp in (("fusion_roc.csv","Design"),("fusion_holdout.csv","Hold")):
    for r in rd(f): fus[r["rule"].lower().replace("_","-"),r["threshold"],sp]=r
names=sorted({k[0] for k in fus})
for r in T[9][1:]:
    n=r[0].lower(); t="55" if "t=55" in n else "40"; n=n.replace(" (t=55)","")
    k=[x for x in names if x.replace(" ","-")==n.replace(" ","-") or x.startswith(n[:6])and n[-5:]==x[-5:]]
    if len(k)!=1: print("name?",n,k); continue
    q=fus[k[0],t,"Design" if r[1].startswith("Design") else "Hold"]; tp,fp_,fn,tn=(float(q[z]) for z in("tp","fp","fn","tn"))
    pr,rc=tp/(tp+fp_),tp/(tp+fn)
    for v,e in zip(r[2:],[f3(pr),f3(rc),f3(fp_/(fp_+tn)),f3(2*pr*rc/(pr+rc)),f3(5*pr*rc/(4*pr+rc)),f"{fp_:.0f} ({q['fp_interior']})",f3(float(q["standing_recall"]))]): eq(10,(r[0],r[1]),v,e)
# T11
for r,q in zip(T[10][1:9],rd("sensitivity.csv")):
    tp,fp_,fn,tn=(float(q[z]) for z in("tp","fp","fn","tn")); pr,rc=tp/(tp+fp_),tp/(tp+fn)
    for v,e in zip(r[1:],[f3(pr),f3(rc),f3((tp+tn)/4000),f3(2*pr*rc/(pr+rc)),f"{fp_:.0f} ({q['fp_interior']})",f"{q['standing_tp']} ({int(q['standing_tp'])/559*100:.1f}%)"]): eq(11,r[0],v,e)
# T9
for r in T[8][1:4]:
    tp,fp_,fn,tn=int(r[1]),int(r[2].split()[0]),int(r[3]),int(r[4]); pr,rc=tp/(tp+fp_),tp/(tp+fn)
    eq(9,r[0],r[5]," / ".join(f3(z) for z in(pr,rc,2*pr*rc/(pr+rc),5*pr*rc/(4*pr+rc)))); eq(9,r[0]+" sum",str(tp+fp_+fn+tn),"4000")
# T12, T13
for tab,l in ((11,100),(12,400)):
    for r in T[tab][1:]:
        q=S24["RAW_40",l,P[r[0]]]; tot=int(q["crit_miss"]+q["warn_miss"]+q["safe_miss"]); ac=f'{q["all_sum"]/40:.2f}/{q["crit_sum"]/q["crit_n"]:.2f}'
        eq(tab+1,r[0],r[1],ac)
        if tab==11: eq(12,r[0],r[2],f'{q["crit_max"]:.0f}'); eq(12,r[0],r[3],f'{q["crit_miss"]:.0f}/22'); eq(12,r[0],r[4],f"{tot}/40")
        else: eq(13,r[0],r[2],f'{q["crit_miss"]:.0f}/22 ({tot}/40)')
        if tab==12:
            for r2 in [z for z in csv.DictReader(open(X+"sweep_ext.csv")) if z["mode"]=="COAL_40_REFRAC" and z["seed"]=="2024" and z["load"]=="400" and z["policy"]==P[r[0]]]:
                t2=int(r2["crit_miss"])+int(r2["warn_miss"])+int(r2["safe_miss"]); eq(13,r[0]+" coal",r[3],f'{r2["crit_miss"]}/{r2["crit_n"]} ({t2}/21)'); eq(13,r[0]+" cavg",r[4],f'{int(r2["crit_sum"])/int(r2["crit_n"]):.2f}')
# T22
rows={r[0]:r for r in T[21][1:]}
for r in T[21][1:]:
    eq(22,r[0],r[3],up(int(r[2].replace(',',''))/1000,2)); eq(22,r[0]+" m",r[5],up(int(r[4].replace(',',''))/1000,2))
# sentences of Section 5 that quote values not shown in a table
text="\n".join(p.text for p in d.paragraphs)
def says(t):
    cnt["text"]+=1
    if t not in text: bad.append(("text","absent",t,""))
m=lambda md,l,p,z="safe":f3(ratio(md,l,p,z).mean())
says(f"{m('LONG_RAW',150,'SAFETY-AWARE')} vs. {m('LONG_RAW',150,'SA-RISK-ONLY')} at 150% LONG_RAW, and {m('LONG_REFRAC25',300,'SAFETY-AWARE')} vs. {m('LONG_REFRAC25',300,'SA-RISK-ONLY')} at 300% and {m('LONG_REFRAC25',400,'SAFETY-AWARE')} vs. {m('LONG_REFRAC25',400,'SA-RISK-ONLY')} at 400% LONG_REFRAC25")
says(f"Zone-FIFO misses {m('LONG_REFRAC25',400,'ZONE-FIFO')} of SAFE and {m('LONG_REFRAC25',400,'ZONE-FIFO','warn')} of WARNING")
MC=[2*int(z["tp"])/(2*int(z["tp"])+int(z["fp"])+int(z["fn"])) for z in rd("sensitivity_mc_holdout.csv")]   # from the counts
says(f"F1 is {f3(np.mean(MC))} ± {f3(np.std(MC,ddof=1))} ({f3(min(MC))}–{f3(max(MC))})")
V=collections.defaultdict(list)
for z in rd("svc_sensitivity.csv"): V[z["mode"],int(z["load"]),z["policy"]].append(int(z["crit_miss"])/int(z["crit_n"]))
v=lambda s,l,p,st="LONG_RAW":np.mean(V[f"{st}@{s}",l,p]); w=lambda *a:f3(v(*a))
A14=sorted({k[2] for k in V}); LD=sorted({k[1] for k in V}); SC=("0.7","1.0","1.3")
def true(name,x):
    cnt["text"]+=1
    if not x: bad.append(("text","statement is false",name,""))
assert len(A14)==14
true("Drop-Expired lowest or tied everywhere",all(v(s,l,"DROP-EXPIRED")<=min(v(s,l,p) for p in A14)+1e-12 for s in SC for l in LD))
true("Zone-FIFO not above EDF or FIFO",all(v(s,l,"ZONE-FIFO")<=min(v(s,l,"EDF"),v(s,l,"FIFO")) for s in SC for l in LD))
says(f"with 1.3× Zone-LIFO ({w('1.3',100,'ZONE-LIFO')}), Latest-Slot ({w('1.3',100,'LATEST-SLOT')}) and Global-LIFO ({w('1.3',100,'GLOBAL-LIFO')}) also beat Zone-FIFO ({w('1.3',100,'ZONE-FIFO')})")
says(f"({m('LONG_RAW',100,'ZONE-LIFO','crit')}, {m('LONG_RAW',100,'LATEST-SLOT','crit')} and {m('LONG_RAW',100,'GLOBAL-LIFO','crit')} vs. {m('LONG_RAW',100,'ZONE-FIFO','crit')} at 100%), while Fixed ({w('1.3',100,'FIXED-SENSOR')}) beats EDF")
says(f"≤ 0.001 at 100% except Latest-Slot ({w('0.7',100,'LATEST-SLOT')})")
true("0.7x at 100%: the other 13 policies",all(float(w("0.7",100,p))<=.001 for p in A14 if p!="LATEST-SLOT"))
base={"LONG_RAW","LONG_REFRAC25"}
dif={(st,l,p):abs(v("1.0",l,p,st)-ratio(st,l,p).mean()) for st in base for l in LD for p in A14}
true("1.0x sweep equals main sweep at 100%",max(x for k,x in dif.items() if k[1]==100)==0); says(f"differ by at most {f3(max(dif.values()))} elsewhere")
# Tables 21 and 23 against the stored gem5 output
import os
GEM=os.path.join(sys.argv[1],"..","..","experiments","results","")
st=[{k:int(re.search(rf"^{k}\s+(\d+)",open(GEM+f+"/stats.txt").read(),re.M)[1]) for k in ("system.cpu.numCycles","simInsts")} for f in ("demo_timing","demo_quiet100","demo_stress")]
cy=[s["system.cpu.numCycles"] for s in st]; ins=[s["simInsts"] for s in st]
exp=[[f"{x:,}" for x in cy],[f"{x:,}" for x in ins],[up(x/1e6,2) for x in cy],[up(i/c,3) for i,c in zip(ins,cy)],[f"+{cy[0]-cy[1]:,} cyc","Baseline",f"+{up((cy[2]-cy[1])/1e3,1)}k cyc (overload)"]]
for r,e in zip(T[20][1:],exp,strict=True):
    for g,x in zip(r[1:],e,strict=True): eq(21,r[0],g,x)
LG={}
for c,f in (("MinorCPU","wcet_minor_run.log"),("TimingSimple","wcet_timing_run.log")):
    for z in re.finditer(r"^(\w+)\s+min=\s*(\d+) p50=\s*(\d+) p95=\s*(\d+) max=\s*(\d+) mean=\s*([\d.]+) .*?mean=\s*([\d.]+) p95=\s*([\d.]+) max=\s*([\d.]+)",open(GEM+f).read(),re.M): LG[z[1],c]=z.groups()[1:]
nm={"Core (No snprintf)":"CoreNoSnprintf","WarningGen (snprintf)":"WarningGen"}
for r in T[22][1:]:
    a=LG[nm.get(r[0],r[0]),r[1]]
    for g,x in zip(r[2:],[f"{int(q):,}" for q in a[:4]]+[f"{a[5]} µs",f"{a[6]} / {a[7]}"],strict=True): eq(23,r[0]+" "+r[1],g,x)
print(dict(cnt)); print(sum(cnt.values()),"checks,",len(bad),"differences"); [print(b) for b in bad]; sys.exit(bool(bad))
