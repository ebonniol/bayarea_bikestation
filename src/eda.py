"""Shared analytical grain, display conventions and report builders."""
from pathlib import Path
from html import escape
import duckdb
import folium as fm
import plotly.graph_objects as go

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs/reports'
OUT.mkdir(exist_ok=True, parents=True)
db = duckdb.connect(config={'threads': 4, 'memory_limit': '2GB'})
sql = db.execute
for alias, file in zip('gstuw', ['station_hour','stations_clean','trips_clean',
                                  'hourly_station_status','weather_clean']):
    db.read_parquet(str(ROOT / f'outputs/processed/{file}.parquet')).create_view(alias)

sql("""create table h as select station_id,hour_start,local_date,hour_of_day hr,
 isodow(local_date) dow, if(isodow(local_date)>5,'Weekend','Weekday') kind,
 ['Winter','Spring','Summer','Autumn'][1+month(local_date)%12//3] season,
 city,weather_zip,arrivals a,departures d,a+d x,a-d net,observations n,clock_status
 from g order by station_id,hour_start""")
rates = 'count(*) as hours, sum(a) arrivals,sum(d) departures,avg(a) inbound,avg(d) outbound,avg(x) activity'
md = ['# Bay Area bike share | Exploratory data analysis\n\n[Interactive figures](eda_dashboard.html)']
body, nav, files = [], [], []
figures = 0

def rows(query):
    return sql(query).fetchall()

def one(query):
    return rows(query)[0]

def section(key, title):
    nav.append(f'<a href="#{key}">{title}</a>')
    body.append(f'<h2 id="{key}">{title}</h2>')
    md.append(f'## {title}\n\n[Figures and tables](eda_dashboard.html#{key})')

def note(message):
    print(message.encode("ascii","replace").decode(), flush=True)
    md.append(message)
    body.append(f'<p>{escape(message)}</p>')

def link(name, title):
    md.append(f'[{title}]({name})')
    body.append(f'<p><a href="{name}">{title} ↗</a></p>')

def fmt(v):
    if v is None:
        return '—'
    if isinstance(v,float):
        return f'{v:,.4g}'
    return f'{v:,}' if isinstance(v,int) else str(v)

def table(title, query, include=True):
    result = sql(query)
    head = [c[0].replace('_',' ') for c in result.description]
    data = result.fetchall()
    grid = [head]+[[fmt(v) for v in r] for r in data]
    body.append(f'<details><summary>{title} · {len(data)} rows</summary><div><table>')
    for i,r in enumerate(grid):
        tag = 'td' if i else 'th'
        body.append('<tr>'+''.join(f'<{tag}>{escape(v)}</{tag}>' for v in r)+'</tr>')
    body.append('</table></div></details>')
    if include:
        grid.insert(1,['---']*len(head))
        md.append(f'### {title}\n\n'+'\n'.join('| '+' | '.join(r)+' |' for r in grid))
    return data

def chart(title, query, unit, mode='line', height=360):
    global figures
    result = sql(query)
    labels = [c[0].replace('_',' ') for c in result.description]
    data = result.fetchall()
    fig = go.Figure()
    if mode=='heat':
        xs,ys = [list(dict.fromkeys(r[i] for r in data)) for i in [0,1]]
        values = {(x,y):v for x,y,v in data}
        fig.add_heatmap(x=xs,y=ys,z=[[values.get((x,y),0) for x in xs] for y in ys],
                        colorscale='Teal',colorbar_title=unit,
                        hovertemplate=labels[0]+' %{x}<br>'+labels[1]+' %{y}<br>%{z:.4g} '+unit+'<extra></extra>')
    else:
        cols = list(zip(*data))
        for name,y in zip(labels[1:],cols[1:]):
            args = dict(name=name,x=cols[0],y=y,hovertemplate='%{x} · %{y:.4g} '+unit+'<extra>'+name+'</extra>')
            if mode=='bar':
                fig.add_bar(**args)
            else:
                fig.add_scatter(mode='lines',**args)
    fig.update_layout(title=dict(text=title,x=.01,font_size=17),height=height,
        xaxis_title=labels[0],yaxis_title=labels[1] if mode=='heat' else unit,
        template='plotly_white',colorway=['#007773','#cf522d','#4455a3','#a67b19','#943964'],
        font=dict(family='Segoe UI, sans-serif',color='#183445'),
        margin=dict(l=65,r=35,t=95,b=70),legend=dict(orientation='h',y=1.02),
        hovermode='closest' if mode=='heat' else 'x unified')
    figures += 1
    body.append(fig.to_html(full_html=False,include_plotlyjs='cdn' if figures==1 else False,
                div_id=f'figure-{figures}',config={'responsive':True,'displaylogo':False}))

def basemap():
    m = fm.Map(tiles='OpenStreetMap',control_scale=True)
    fm.TileLayer('Esri.WorldImagery',name='Satellite · Esri',overlay=False).add_to(m)
    m.fit_bounds([[37.31,-122.44],[37.82,-121.86]])
    return m

def save_map(m,name,title,legend):
    fm.LayerControl(collapsed=False).add_to(m)
    m.get_root().html.add_child(fm.Element(f"""<div style="position:fixed;bottom:30px;left:12px;
    background:white;padding:13px;max-width:320px;z-index:999;font:14px/1.5 Segoe UI;
    box-shadow:0 1px 8px #0003"><b>{title}</b><br>{legend}</div>"""))
    m.save(str(OUT/name))
    files.append(name)
    link(name,title)

def publish():
    page = """<!doctype html><html lang="en"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Bay Area | Station hours</title><style>
    body{color:#193849;margin:auto;max-width:1040px;padding:3vw;font:17px/1.6 Segoe UI,sans-serif}
    header{border-top:6px solid #087771;padding-top:22px;letter-spacing:2px;color:#087771}
    h1,h2{font:normal clamp(30px,5vw,58px)/1.08 Georgia;margin:25px 0}
    h2{border-top:1px solid #aac3c4;padding-top:30px;font-size:34px;margin-top:55px}
    p{max-width:84ch}a{color:#006963}nav a{display:inline-block;margin-right:20px}
    details{margin:12px 0;background:#f2f7f6;padding:10px}summary{cursor:pointer}
    details div{overflow:auto;max-height:460px}table{border-collapse:collapse;font-size:14px}
    td,th{padding:6px 12px;border-bottom:1px solid #ccdada;text-align:right;white-space:nowrap}
    th{position:sticky;top:0;background:#184453;color:white}td:first-child{text-align:left}
    footer{margin:45px 0}</style><header id="top">BAY AREA / 2013–2015</header>
    <h1>Bike share through the day</h1><nav>"""
    page += ''.join(nav)+'</nav>'+''.join(body)+'<footer><a href="#top">Back to contents ↑</a></footer></html>'
    for name,content in [('eda_dashboard.html',page),('exploratory_data_analysis.md','\n\n'.join(md)+'\n')]:
        (OUT/name).write_text(content,encoding='utf8')
        files.append(name)
