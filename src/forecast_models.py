"""Pooled log-link regressions and bounded count boosting experiments."""
from time import perf_counter
import numpy as np
import lightgbm as lgb
from scipy import sparse
from scipy.optimize import minimize
from forecast_features import CAL, HIST, GEO, FEATURES

SEED=409
BASE=["weekly_mean","naive","poisson","poisson_history"]
TREES={"calendar":CAL,"history":CAL+HIST,"context":FEATURES,"deep":FEATURES}
MODELS=BASE+["nb2"]+list(TREES)+["hurdle"]
PARAM=dict(seed=SEED,num_threads=4,verbosity=-1,learning_rate=.12,
           max_bin=63,min_data_in_leaf=80,force_col_wise=True,deterministic=True)


def design(frame,target,history):
    # Fixed category domains, no fitting on future rows.
    codes=[(frame.station_id,85),(frame.hour+24*frame.weekend,48),
           (frame.dow,7),(frame.month,13),(frame.observed,2)]
    ids=np.arange(len(frame))
    blocks=[sparse.csr_matrix((np.ones(len(ids)),(ids,x.to_numpy())),shape=(len(ids),n))
            for x,n in codes]
    if history:
        blocks.append(sparse.csr_matrix(np.log(.15+frame[[target+"_"+v for v in ("type","week","rolling")]].values)))
    return sparse.hstack(blocks,format="csr")


def regression(X,y,alpha=0):
    # Diagonal preconditioning and ridge on original log-link coefficients.
    scale=1/np.sqrt(np.asarray(X.power(2).sum(axis=0)).ravel()+10)
    def loss(v):
        b=v*scale
        eta=X@b
        mu=np.exp(eta)
        value=(1/alpha+y)*np.log1p(alpha*mu) if alpha else mu
        grad=X.T@((mu-y)/(1+alpha*mu))
        return (value-y*eta).sum()+5*b@b, (grad+10*b)*scale
    fit=minimize(loss,np.zeros(X.shape[1]),jac=True,method="L-BFGS-B",
                 options={"maxiter":300,"ftol":1e-6})
    if not fit.success:
        raise RuntimeError(str(fit))
    return fit.x*scale,fit.nit


def boost(x,y,cols,objective,leaves,rounds):
    dataset=lgb.Dataset(x,label=y,feature_name=cols,categorical_feature=["station_id","city_code"])
    return lgb.train(dict(PARAM,objective=objective,num_leaves=leaves),dataset,num_boost_round=rounds)


def fit_predict(train,test,target,models,fold,smoke=False):
    y=train[target].values.astype(float)
    preds,log,importance={},[],[]
    for name in models:
        start=perf_counter()
        alpha=0.
        iterations=0
        if name in ("weekly_mean","naive"):
            trained=start
            mu=test[target+("_week" if name=="weekly_mean" else "_lag7")].to_numpy()
        elif name in ("poisson","poisson_history","nb2"):
            history=name!="poisson"
            X=design(train,target,history)
            beta,iterations=regression(X,y)
            if name=="nb2":
                mean=np.exp(X@beta)
                alpha=max(1e-5,(((y-mean)**2-y).sum()/(mean**2).sum()))
                beta,n=regression(X,y,alpha)
                iterations+=n
            del X
            trained=perf_counter()
            mu=np.exp(design(test,target,history)@beta)
        else:
            cols=TREES.get(name,FEATURES)
            x=train[cols].to_numpy(dtype=np.float32)
            hurdle=name=="hurdle"
            iterations=5 if smoke else 75
            model=boost(x,(y>0).astype(float) if hurdle else y,cols,
                        "binary" if hurdle else "poisson",63 if name=="deep" else 31,iterations)
            if hurdle:
                positive=boost(x[y>0],y[y>0]-1,cols,"poisson",31,iterations)
            del x
            trained=perf_counter()
            z=test[cols].to_numpy(dtype=np.float32)
            mu=model.predict(z,num_threads=4)
            if hurdle:
                preds[name+"_zero"]=1-mu
                mu=mu*(1+positive.predict(z,num_threads=4))
        end=perf_counter()
        if name in TREES or name=="hurdle":
            gains=model.feature_importance("gain")
            for col,gain in zip(cols,gains):
                importance.append([fold,target,name,col,"gain_share",gain/max(gains.sum(),1)])
            if hurdle and fold=="2015-06":
                gains=positive.feature_importance("gain")
                for col,gain in zip(cols,gains):
                    importance.append([fold,target,name,col,"positive_gain_share",gain/max(gains.sum(),1)])
            if fold=="2015-06":
                rng=np.random.default_rng(SEED)
                for j,col in enumerate(cols):
                    tmp=z[:,j].copy()
                    z[:,j]=rng.permutation(tmp)
                    perturbed=model.predict(z,num_threads=4)
                    if hurdle:
                        perturbed*=1+positive.predict(z,num_threads=4)
                    eligible=test.ordinary.to_numpy(dtype=bool)
                    truth=test[target].to_numpy()
                    delta=np.abs(perturbed-truth)[eligible].mean()-np.abs(mu-truth)[eligible].mean()
                    importance.append([fold,target,name,col,"permuted_mae_increase",delta])
                    z[:,j]=tmp
        if not (np.isfinite(mu).all() and (mu>=0).all()):
            raise ValueError(name)
        preds[name]=mu
        log.append([fold,target,name,len(train),len(test),trained-start,end-trained,alpha,iterations])
        print(f"{fold} {target} {name} {end-start:.2f}s",flush=True)
    return preds,log,importance
