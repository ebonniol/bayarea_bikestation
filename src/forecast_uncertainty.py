"""Prequential marginal count uncertainty and historical residual dependence."""
import numpy as np
import pandas as pd
from scipy.stats import poisson, nbinom
from forecast_features import TARGETS
from forecast_models import MODELS

EDGES=[0,.05,.25,.5,1,2,5,10,np.inf]


def bins(p):
    return np.searchsorted(EDGES,p,side="right")-1


def dispersion(y,mu):
    return np.clip((((y-mu)**2-y).sum()/max((mu**2).sum(),1e-8)),0,5)


def intervals(f,model):
    # f is ordered by date. No fitting on the final two months.
    out=f[["station_id","stamp","fold"]].copy()
    result=[]
    for t in TARGETS:
        mu=f[t+"_"+model].to_numpy(dtype=float)
        y=f[t].to_numpy(dtype=float)
        bucket=bins(mu)
        alpha=np.zeros(len(y))
        for fold in f.fold.unique():
            now=f.fold.eq(fold).to_numpy()
            earlier=(f.stamp<f.loc[now,"stamp"].min()).to_numpy()&f.ordinary.to_numpy()
            for b in np.unique(bucket[now]):
                use=earlier&(bucket==b)
                if use.sum()>=100:
                    alpha[now&(bucket==b)]=dispersion(y[use],mu[use])
        nb=(alpha>1e-4)&(mu>0)
        out[t+"_alpha"]=alpha
        out[t+"_zero"]=np.exp(-mu)
        out.loc[nb,t+"_zero"]=(1+alpha[nb]*mu[nb])**(-1/alpha[nb])
        for level in [80,95]:
            tail=(100-level)/200
            for suffix,q in [("lo",tail),("hi",1-tail)]:
                values=poisson.ppf(q,mu)
                values[nb]=nbinom.ppf(q,1/alpha[nb],1/(1+alpha[nb]*mu[nb]))
                out[f"{t}_{suffix}{level}"]=values.astype(int)
            lo=out[f"{t}_lo{level}"].values
            hi=out[f"{t}_hi{level}"].values
            diagnostics=pd.DataFrame(dict(coverage=((y>=lo)&(y<=hi)).astype(float),
                width=hi-lo,interval_score=hi-lo+(np.maximum(lo-y,0)+np.maximum(y-hi,0))/tail,
                brier=(out[t+"_zero"]-(y==0))**2))
            for dimension,key in {"network":np.zeros(len(y),int),"city":f.city,"activity":f.activity,
                                  "peak":f.hour.isin([7,8,9,16,17,18])}.items():
                g=diagnostics[f.ordinary].groupby([f.fold.eq("test").map({True:"test",False:"validation"}),
                    pd.Series(key).rename("group_value")])
                summary=g.mean().assign(n=g.size()).reset_index()
                result.append(summary.assign(dimension=dimension,target=t,level=level))
    return out,pd.concat(result,ignore_index=True)


def diagnostics(val,log):
    records=[]
    for t in TARGETS:
        for name in MODELS:
            for fold,g in val[val.ordinary].groupby("fold"):
                y=g[t].to_numpy(float)
                mu=g[t+"_"+name].to_numpy(float)
                alpha=log.loc[(log.target==t)&(log.model==name)&(log.fold==fold),"alpha"].iloc[0]
                if name=="hurdle":
                    p0=g[t+"_hurdle_zero"].values
                elif name=="nb2":
                    p0=(1+alpha*mu)**(-1/alpha)
                else:
                    p0=np.exp(-mu)
                # Evaluate reference count intervals on the same labels as zero rates.
                # For the hurdle model use a shifted Poisson above the zero mass.
                if name=="hurdle":
                    excess=np.maximum(0,mu/(1-p0).clip(min=1e-12)-1)
                    def quantile(q):
                        return np.where(q<=p0,0,1+poisson.ppf(((q-p0)/(1-p0).clip(min=1e-12)).clip(1e-10,1),excess))
                elif name=="nb2":
                    def quantile(q):
                        return nbinom.ppf(q,1/alpha,1/(1+alpha*mu))
                else:
                    def quantile(q):
                        return poisson.ppf(q,mu)
                lo,hi=quantile(.1),quantile(.9)
                inside=(lo<=y)&(y<=hi)
                score=hi-lo+10*(np.maximum(lo-y,0)+np.maximum(y-hi,0))
                bucket=bins(mu)
                for b in np.unique(bucket):
                    mask=bucket==b
                    a,m,z=y[mask],mu[mask],p0[mask]
                    records.append([name,t,fold,EDGES[b],len(a),a.mean(),m.mean(),a.var(),
                         (a==0).mean(),z.mean(),((a==0)-z).dot((a==0)-z)/len(a),dispersion(a,m),
                         inside[mask].mean(),score[mask].mean()])
    return pd.DataFrame(records,columns="model target fold lower n actual expected variance observed_zero implied_zero brier alpha coverage80 interval_score80".split())


def dependence(f,model):
    r=f.loc[f.ordinary,["station_id","stamp","city","day","hour","fold"]].copy()
    for t in TARGETS:
        r[t]=f[t]-f[t+"_"+model]
    stats=[]
    for label,part in r.groupby(r.fold.eq("test")):
        a=part.set_index(["stamp","station_id"])
        for t in TARGETS:
            wide=a[t].unstack().asfreq("h")
            temporal=wide.corrwith(wide.shift()).mean()
            corr=wide.corr().values
            city=part.drop_duplicates("station_id").set_index("station_id").city.loc[wide.columns].values
            same=city[:,None]==city[None,:]
            np.fill_diagonal(same,False)
            stats.append(["test" if label else "validation",t,part.arrivals.corr(part.departures),
                          temporal,np.nanmean(corr[same]) if same.any() else np.nan,np.nanmean(corr[city[:,None]!=city[None,:]])])
    return pd.DataFrame(stats,columns="period target paired_corr mean_lag1 within_city between_city".split())


def draw_block(validation,example,model,seed):
    """Reuse a whole prior day of paired errors across stations, with clipping."""
    pool=validation[validation.ordinary & (validation.weekend==example.weekend.iloc[0])]
    counts=pool.groupby("day").size()
    chosen=np.random.default_rng(seed).choice(counts[counts==len(example)].index)
    bank=pool[pool.day==chosen].set_index(["station_id","hour"])
    b=bank.loc[pd.MultiIndex.from_frame(example[["station_id","hour"]])]
    out=example[["station_id","stamp"]].copy()
    for t in TARGETS:
        out[t]=np.rint(np.maximum(0,example[t+"_"+model].values+(b[t]-b[t+"_"+model]).values)).astype(int)
    return out.assign(source_day=chosen,kind="statistical_block_draw",seed=seed)
