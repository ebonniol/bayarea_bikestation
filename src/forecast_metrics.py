import numpy as np
import pandas as pd
from scipy.special import xlogy
from forecast_models import BASE, MODELS
from forecast_features import TARGETS


def errors(f,name,t):
    net=t=="net"
    y=f.arrivals-f.departures if net else f[t]
    p=f["arrivals_"+name]-f["departures_"+name] if net else f[t+"_"+name]
    e=p-y
    peak=f.hour.isin([7,8,9,16,17,18])
    r=pd.DataFrame(dict(actual=y,predicted=p,bias=e,mae=e.abs(),rmse=e**2,
                        peak_mae=e.abs().where(peak),weight=y.abs(),weighted=e.abs()*y.abs()))
    if net:
        r["direction"]=(np.sign(y)==np.sign(p)).astype(float).where(y!=0)
    else:
        mu=p.clip(lower=1e-9)
        r["deviance"]=2*(xlogy(y,y/mu)-y+mu)
        r["zero_rate"]=(y==0).astype(float)
    return r


def aggregate(r,key):
    group=r.groupby(key,observed=True)
    s=group.mean()
    s["n"]=group.size()
    s[["actual","predicted"]]=group[["actual","predicted"]].sum()
    s["rmse"]=np.sqrt(s.rmse)
    s["activity_weighted_mae"]=s.weighted/s.weight.replace(0,np.nan)
    if "deviance" in s:
        s["wape"]=s.mae*s.n/s.actual.replace(0,np.nan)
    return s.drop(columns=["weight","weighted"]).rename_axis("level").reset_index()


def score(f,models,period,detail=True):
    f=f.loc[f.ordinary].reset_index(drop=True)
    frames=[]
    keys=dict(network=np.zeros(len(f),int),fold=f.fold,city=f.city,station=f.station_id,activity=f.activity)
    if detail:
        keys.update(hour=f.hour,horizon=f.horizon,dow=f.dow,weekend=f.weekend,holiday=f.observed,
                    commute=np.select([f.hour.between(7,9),f.hour.between(16,18)],["am","pm"],"other"))
    for name in models:
        for t in TARGETS+["net"]:
            r=errors(f,name,t)
            if detail:
                keys["positive"]=r.actual>0 if t!="net" else np.sign(r.actual)
            for dimension,key in keys.items():
                a=aggregate(r,key)
                if dimension=="network":
                    for k in ["station_id","city"]:
                        a["macro_"+k]=r.mae.groupby(f[k]).mean().mean()
                    if t=="net":
                        daily=r.bias.groupby([f.station_id,f.day]).sum()
                        a["daily_mae"]=daily.abs().mean()
                        a["daily_bias"]=daily.mean()
                frames.append(a.assign(period=period,model=name,target=t,dimension=dimension))
    return pd.concat(frames,ignore_index=True)


def select(scores):
    """Fixed validation-only joint ranking. Resolve ties by simpler model order."""
    assert set(scores.period)=={"validation"} and "test" not in set(scores.level)
    network=scores[scores.dimension=="network"]
    endpoints=network[network.target!="net"]
    s=endpoints.groupby("model")[["mae","peak_mae","macro_city","macro_station_id"]].mean()
    s["net"]=network[network.target=="net"].set_index("model").mae
    s["rank_score"]=(s.rank()*[.55,.15,.1,.05,.15]).sum(axis=1)
    s=s.reindex(MODELS).sort_values("rank_score",kind="stable")
    baseline=s.loc[BASE].sort_values("mae").index[0]
    winner=s.index[0]
    folds=scores[(scores.dimension=="fold")&(scores.target!="net")].groupby(["model","level"]).mae.mean().unstack()
    wins=(folds.loc[winner]<folds.loc[baseline]).sum()
    if winner not in BASE and (wins<=len(folds.columns)/2 or s.loc[winner,"mae"]>=s.loc[baseline,"mae"]):
        winner=baseline
    return winner,baseline,s.reset_index()


def sensitivity(f,raw,model):
    import duckdb
    from forecast_features import DATA
    daily=raw.groupby(["station_id",raw.stamp.dt.normalize()])[TARGETS].sum().sum(axis=1)
    run=daily.ne(0).groupby(level=0).cumsum()
    silent=daily.eq(0).groupby([daily.index.get_level_values(0),run]).transform("sum")
    flags=(daily.eq(0)&(silent>=7)).reindex(pd.MultiIndex.from_arrays([f.station_id,f.day])).to_numpy()
    r=raw.sort_values(["station_id","stamp"]).copy()
    next_open=r.groupby("station_id")[["opening_bikes","opening_docks"]].shift(-1)
    same=(next_open.opening_bikes+next_open.opening_docks==r.opening_bikes+r.opening_docks)
    r["residual"]=(next_open.opening_bikes-r.opening_bikes-r.arrivals+r.departures).where(same)
    r=r.set_index(["station_id","stamp"]).reindex(pd.MultiIndex.from_arrays([f.station_id,f.stamp]))
    with duckdb.connect() as db:
        db.read_parquet(str(DATA/"trips_clean.parquet")).create_view("trips")
        bad=db.execute("""select origin station_id,date_trunc('hour',departed_at) stamp from trips where long_trip or duration_mismatch
        union select destination,date_trunc('hour',arrived_at) from trips where long_trip or duration_mismatch""").df()
    extreme=r.index.isin(pd.MultiIndex.from_frame(bad))
    missing=r.status_missing.to_numpy()
    cases={"ordinary":True,"with_dst":True,"omit_silence":~flags,"omit_telemetry_gaps":~missing,
           "omit_duration_flags":~extreme,"restricted":~(flags|missing|extreme),
           "unexplained_change":r.residual.fillna(0).ne(0).to_numpy(),"stable_balance":r.residual.eq(0).fillna(False).to_numpy(dtype=bool)}
    result=[]
    for label,mask in cases.items():
        keep=np.ones(len(f),bool) if label=="with_dst" else f.ordinary.to_numpy(dtype=bool)&np.asarray(mask,dtype=bool)
        for t in TARGETS+["net"]:
            e=errors(f[keep],model,t)
            result.append([label,t,len(e),len(f)-len(e),e.mae.mean(),e.bias.mean()])
    return pd.DataFrame(result,columns=["sample","target","n","excluded","mae","bias"])
