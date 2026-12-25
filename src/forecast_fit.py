from pathlib import Path
import json
import duckdb
import pandas as pd
import numpy as np
from forecast_features import TARGETS, build, load, ROOT
from forecast_models import MODELS, fit_predict

META=["station_id","station_name","city","latitude","longitude","dock_count","origin",
      "stamp","horizon","ordinary","observed","hour","dow","weekend","day","activity","fold"]
LOG="fold target model train_rows predict_rows fit_s predict_s alpha iterations".split()
IMP="fold target model feature statistic value".split()


def save(df,path):
    with duckdb.connect() as con:
        con.from_df(df).write_parquet(str(path),compression="zstd")


def split(f,month,advance,final=False):
    first=pd.Timestamp(month+"-01")
    stop=pd.Timestamp("2015-09-01") if final else first+pd.offsets.MonthBegin()
    boundary=first-pd.Timedelta(hours=advance)
    train=f[(f.stamp<boundary)&f.ordinary]
    test=f[(f.day>=first)&(f.day<stop)].copy()
    assert train.stamp.max()<test.origin.min()
    if not final:
        assert stop<=pd.Timestamp("2015-07-01")
    return train,test


def prepare(advance,smoke):
    raw=load()
    if smoke:
        raw=raw[raw.station_id.isin(raw.groupby("city").station_id.min())]
    f=build(raw,advance)
    initial=f[(f.stamp<pd.Timestamp("2015-01-01")-pd.Timedelta(hours=advance))&f.ordinary]
    activity=initial.groupby("station_id")[TARGETS].mean().sum(axis=1)
    f["activity"]=f.station_id.map(pd.qcut(activity.rank(method="first"),3,labels=["low","middle","high"])).astype(str)
    return f


def predict(f,months,models,advance,smoke,final=False):
    logs,imp,out=[],[],[]
    for month in months:
        train,test=split(f,month,advance,final)
        test["fold"]="test" if final else month
        frame=test[META+TARGETS].copy()
        for target in TARGETS:
            p,l,i=fit_predict(train,test,target,models,test.fold.iloc[0],smoke)
            logs+=l
            imp+=i
            for key,vals in p.items():
                frame[target+"_"+key]=vals
        out.append(frame)
    return pd.concat(out,ignore_index=True),pd.DataFrame(logs,columns=LOG),pd.DataFrame(imp,columns=IMP)


def validation(work,advance=0,smoke=False):
    work.mkdir(parents=True,exist_ok=True)
    f=prepare(advance,smoke)
    months=["2015-06"] if smoke else [f"2015-{i:02}" for i in range(1,7)]
    val,log,imp=predict(f,months,MODELS,advance,smoke)
    save(val,work/"validation_cache.parquet")
    log.to_csv(work/"training.csv",index=False)
    imp.to_csv(work/"importance.csv",index=False)
    return f,val,log,imp
