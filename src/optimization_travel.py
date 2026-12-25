"""Cached spherical distance matrices or supplied directed road matrices."""
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import math
import numpy as np


def matrix(s,c,cfg,folder):
    xy=s[["latitude","longitude"]]
    if cfg["depot"]=="manual":
        center=cfg["coordinates"][s.city.iloc[0]]
    elif cfg["depot"]=="weighted":
        demand=c.eval("served_rental+served_return+miss_rental+miss_return").groupby(c.station_id).mean()
        center=np.average(xy,axis=0,weights=demand.loc[s.index])
    elif cfg["depot"]=="centroid":
        center=xy.mean().values
    else:
        raise ValueError("depot method")
    coords={int(i):list(p) for i,p in zip(s.index,xy.values)}
    coords[0]=coords[-1]=list(center)
    if any(len(p)!=2 or not(-90<=p[0]<=90 and -180<=p[1]<=180) for p in coords.values()):
        raise ValueError("coordinates")
    road=cfg["distance"]=="road"
    supplied=json.loads(Path(cfg["road_file"]).read_text()) if road else None
    if not road and cfg["distance"]!="geodesic":
        raise ValueError("unknown source")
    meta=dict(coords=coords,source=cfg["distance"],units=["km","minutes"],speed=cfg["speed"],
              factor=cfg["factor"],version="sphere-6371.0088")
    if road:
        if supplied["units"]!=meta["units"] or supplied["coords"]!={str(i):p for i,p in coords.items()}:
            raise ValueError("road input mismatch")
        meta.update(version=supplied["version"],provider=supplied["source"],
                    digest=hashlib.sha256(json.dumps(supplied).encode()).hexdigest())
    key=hashlib.sha256(json.dumps(meta,sort_keys=True).encode()).hexdigest()[:20]
    path=folder/(key+".json")
    if path.exists():
        rows=json.loads(path.read_text())["pairs"]
    elif road:
        rows=supplied["pairs"]
    else:
        rows=[]
        for i,p in coords.items():
            for j,q in coords.items():
                a,b,x,y=map(math.radians,p+q)
                h=math.sin((a-x)/2)**2+math.cos(a)*math.cos(x)*math.sin((b-y)/2)**2
                d=12742.0176*math.asin(math.sqrt(min(1,h)))*cfg["factor"]
                rows.append([i,j,d,d*60/cfg["speed"]])
    pairs={(i,j):(d,t) for i,j,d,t,*geometry in rows}
    if len(rows)!=len(coords)**2 or set(pairs)!={(i,j) for i in coords for j in coords}:
        raise ValueError("missing or duplicate matrix pairs")
    for (i,j),(d,t) in pairs.items():
        if road and i!=j and d is None and t is None:
            continue
        if d is None or t is None or not math.isfinite(d+t) or min(d,t)<0 or (i==j and d+t!=0):
            raise ValueError("invalid distance or duration")
        if not road and not np.allclose(pairs[j,i],(d,t)):
            raise ValueError("asymmetric sphere")
    if not path.exists():
        path.write_text(json.dumps(dict(**meta,id=key,created=datetime.now(timezone.utc).isoformat(),pairs=rows)))
    return {ij:v for ij,v in pairs.items() if v[0] is not None},coords,key
