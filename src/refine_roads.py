"""Optional, cached noncommercial demonstration using public station coordinates only."""
import datetime
import json
import sys
import time
import urllib.request
from refine_exact import case,F
from optimization_travel import matrix


def pilot(index):
    row,cfg,s,c,_,coords,_=case(index)
    path=F/f"road_{index}.json"
    if not path.exists():
        nodes=[0]+list(map(int,s.index))
        points=";".join(f"{coords[i][1]:.6f},{coords[i][0]:.6f}" for i in nodes)
        url="https://routing.openstreetmap.de/routed-car/table/v1/driving/"+points+"?annotations=distance,duration"
        request=urllib.request.Request(url,headers={"User-Agent":"BayAreaBikeStation-Research/6.1 (noncommercial local benchmark)"})
        with urllib.request.urlopen(request,timeout=25) as response:
            result=json.load(response)
        if result["code"]!="Ok":
            raise ValueError(result["code"])
        snaps={i:dict(original=coords[i],snapped=result["sources"][j]["location"][::-1],
                      metres=result["sources"][j]["distance"],review=result["sources"][j]["distance"]>100)
               for j,i in enumerate(nodes)}
        pairs=[]
        for i in coords:
            for j in coords:
                a,b=nodes.index(max(0,i)),nodes.index(max(0,j))
                d=result["distances"][a][b]
                t=result["durations"][a][b]
                if (d is None)!=(t is None):
                    raise ValueError("inconsistent reachability")
                pairs.append([i,j,None if d is None else d/1000,None if t is None else t/60])
        path.write_text(json.dumps(dict(source="FOSSGIS OSRM car / OpenStreetMap contributors",
            version=result.get("data_version","unknown"),retrieved=datetime.datetime.now(datetime.timezone.utc).isoformat(),
            coords=coords,units=["km","minutes"],pairs=pairs,snaps=snaps)))
    cfg.update(distance="road",road_file=str(path))
    d,_,key=matrix(s,c,cfg,F)
    print(row.city,len(d),key,flush=True)


if __name__=="__main__":
    for arg in sys.argv[1:]:
        pilot(int(arg))
        time.sleep(2)
