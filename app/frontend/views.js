L.control.zoom({position:'topleft'}).addTo(map)
function fit(){
  if(result)map.fitBounds([...result.stations.map(s=>s.xy),result.depot],{animate:false,paddingTopLeft:[42,123],paddingBottomRight:[40,$('timeline').offsetHeight+54]})
}
$('fit').onclick=fit
panel('settings',false); panel('results',!narrow())
matchMedia('(max-width:1000px)').addEventListener('change',()=>{
  panel('settings',false); panel('results',!narrow())
})
const blue='#2163b2',orange='#b34519',green='#007760',gray='#536779'
const scales=[[orange,'#a37311',green,blue], [green,'#957016','#cb531d','#962146']]
const key=(color,text)=>'<span><i style="background:'+color+'"></i>'+text+'</span>'
const shown=new Set()
function segment(id,onChange){
  const group=$(id)
  const select=index=>{
    group.selectedIndex=index
    group.value=group.children[index].textContent
    Array.from(group.children).forEach((button,i)=>button.setAttribute('aria-pressed',index===i))
  }
  select(0)
  Array.from(group.children).forEach((button,i)=>button.onclick=()=>{select(i);onChange(i)})
  return select
}
const setView=segment('view',()=>{draw();fit()})
segment('stage',()=>draw())
const setTab=segment('tabs',openTab)
function openTab(index){
  setTab(index)
  for(const [i,id] of ['overview','trips','technical'].entries())$(id).hidden=index!==i
  $('results').scrollTop=0
}
function inspectStation(s){
  selected=s
  $('matches').hidden=true
  panel('results',true)
  $('results').scrollTop=0
  draw()
  $('back').focus({preventScroll:true})
}
function search(){
  const q=$('search').value.trim().toLowerCase()
  const list=$('matches')
  list.replaceChildren()
  list.hidden=!result
  for(const s of result?.stations||[]){
    if(!s.name.toLowerCase().includes(q))continue
    const button=document.createElement('button')
    button.textContent=s.name
    button.onclick=()=>{$('search').value=s.name;inspectStation(s)}
    list.append(button)
  }
  if(!list.children.length)list.textContent='No matching stations'
}
$('search').oninput=search
$('search').onfocus=search
$('lookup').onkeydown=e=>{
  if(e.key==='Escape')$('matches').hidden=true
  if(e.key==='Enter'&&e.target===$('search'))$('matches').firstElementChild?.click()
  if(e.key==='ArrowDown')$('matches').firstElementChild?.focus()
}
document.addEventListener('pointerdown',e=>{if(!e.target.closest('#lookup'))$('matches').hidden=true})
$('lookup').onfocusout=e=>{if(!$('lookup').contains(e.relatedTarget))$('matches').hidden=true}
$('hot').onclick=()=>{
  $('hot').setAttribute('aria-pressed',$('hot').getAttribute('aria-pressed')!=='true')
  draw();fit()
}
function draw(){
  overlay.clearLayers()
  const h=+$('hour').value,m=$('view').selectedIndex,after=!$('stage').selectedIndex,risk=$('risk').selectedIndex
  $('time').textContent=String(h).padStart(2,'0')+':00'
  if(!result)return
  $('clock').hidden=m!==1&&(!selected||$('results').hidden)
  if($('clock').hidden&&timer)playback(false)
  $('compare').hidden=m!==1&&m!==2;$('risk').hidden=m!==2;$('routes').hidden=m!==0
  $('legend').innerHTML=[
    key(green,'+ Delivered bikes')+key(blue,'− Collected bikes')+key(gray,'No move')+' · D hypothetical depot',
    'Bikes at hour end · % of docks · '+['<20%','20–49%','50–79%','≥80%'].map((v,i)=>key(scales[0][i],v)).join(''),
    'Expected failures / day · '+['<1','1–<3','3–<6','≥6'].map((v,i)=>key(scales[1][i],v)).join(''),
    'Registered docks · Larger circles indicate more docks'
  ][m]
  const high=$('hot').getAttribute('aria-pressed')==='true'
  const total=s=>s.before[0]+s.before[1]
  const leaders=high?[...result.stations].sort((a,b)=>total(b)-total(a)).slice(0,5):[]
  if(high)$('legend').innerHTML+='<div class="highlight">Gold rings · Top '+leaders.length+' for daily failures before moves (both types)</div>'
  if(!m)for(const r of result.routes){
    if(!shown.has(r.vehicle))continue
    const path=result.stops.filter(e=>e.vehicle===r.vehicle).map(e=>[e.lat,e.lon])
    L.polyline(path,{color:colors[r.vehicle],weight:4,dashArray:'8 5'}).addTo(overlay)
  }
  const priority=s=>s===selected?3:leaders.includes(s)?2:s.end!==s.start?1:0
  const placed=[]
  function pin(xy,label,color,title,size,s){
    const p=map.latLngToLayerPoint(xy)
    let q=p
    for(let n=1;placed.some(([a,b])=>a.distanceTo(q)<(b+size)/2+(high?12:8))&&n<400;n++){
      const t=n*2.4,r=8*Math.sqrt(n)
      q=p.add([r*Math.cos(t),r*Math.sin(t)])
    }
    placed.push([q,size])
    const pos=map.layerPointToLatLng(q)
    if(q!==p)L.polyline([xy,pos],{color:'#223849',weight:1.5,interactive:false}).addTo(overlay)
    const marker=L.marker(pos,{icon:L.divIcon({className:'',iconSize:[size,size],
      html:'<div class="pin '+(leaders.includes(s)?'high ':'')+(s===selected?'chosen':'')+'" style="background:'+color+'">'+label+'</div>'})}).addTo(overlay).bindTooltip(title)
    marker.getElement().setAttribute('aria-label',title)
    if(s)marker.on('click',()=>inspectStation(s))
  }
  if(!m)pin(result.depot,'D','#142c3f','Hypothetical depot · '+result.stock+' bikes',26)
  for(const s of [...result.stations].sort((a,b)=>priority(b)-priority(a))){
    const d=s.end-s.start,stop=result.stops.find(e=>e.node===s.id),stock=s.hours[h][after?5:4]
    const loss=(after?s.after:s.before),v=loss[risk],pct=100*stock/s.capacity
    let label=d>0?'+'+d:d||'·',color=d>0?green:d?blue:gray,size=d?30:21
    let note=d?label+' bikes at opening':'No opening move'
    if(!m&&stop&&shown.has(stop.vehicle))label+='<sub style="background:'+colors[stop.vehicle]+'">'+stop.seq+'</sub>'
    if(m===1){
      color=scales[0][pct<20?0:pct<50?1:pct<80?2:3];label=Math.round(pct)+'%';size=34
      note=$('time').textContent+' end · '+fmt(stock)+' / '+s.capacity+' bikes · '+$('stage').value
    }else if(m===2){
      color=scales[1][v<1?0:v<3?1:v<6?2:3];label=v.toFixed(1);size=32
      note=fmt(loss[0])+' missed rentals · '+fmt(loss[1])+' blocked returns / day · '+$('stage').value
    }else if(m===3){
      label=s.capacity;color=blue;size=12+4*Math.sqrt(s.capacity);note=label+' docks'
    }
    pin(s.xy,label,color,s.name+' · '+note,size,s)
  }
  detail()
}
map.on('zoomend',draw)
$('risk').onchange=()=>{draw();fit()}
function tick(){
  $('time').textContent=$('hour').value.padStart(2,'0')+':00'
  if($('view').selectedIndex===1)draw()
  else detail()
}
$('hour').oninput=tick
let timer
function playback(on){
  clearInterval(timer);timer=null
  $('play').textContent=on?'Ⅱ':'▶';$('play').setAttribute('aria-label',on?'Pause':'Play')
  if(on)timer=setInterval(()=>{$('hour').value=(+$('hour').value+1)%24;tick()},1000/+$('speed').value)
}
$('play').onclick=()=>playback(!timer)
$('speed').onchange=()=>playback(!!timer)

function chart(name,first,second,max,legend){
  const h=+$('hour').value,x=j=>30+j*11
  const line=(i,color,dash)=>'<polyline fill="none" stroke="'+color+'" stroke-dasharray="'+dash+'" stroke-width="2" points="'+selected.hours.map((r,j)=>[x(j),81-68*r[i]/max].join(',')).join(' ')+'"/>'
  return '<h3>'+name+'</h3>'+legend+'<svg class="plot" aria-label="'+name+'" viewBox="0 0 298 104">'+
    '<path stroke="#becbd1" d="M30 13H283M30 81H283"/><text y="17">'+max+'</text><text y="81">0</text>'+
    [0,6,12,18,23].map(j=>'<text x="'+(x(j)-6)+'" y="99">'+j+'h</text>').join('')+
    '<path stroke="#182f45" d="M'+x(h)+' 4V85"/>'+line(first,blue,'4 2')+line(second,green,'none')+'</svg>'
}
function detail(){
  const s=selected,h=+$('hour').value
  $('summary').hidden=!!s
  if(!s){$('detail').innerHTML='';return}
  const [d,a,od,oa,before,after]=s.hours[h],delta=s.end-s.start
  const flows=key(blue,'Completed trips')+key(green,'Forecast')
  $('detail').innerHTML='<button id="back">← Daily results</button><h2>'+s.name+'</h2>'+s.capacity+' registered docks · '+s.start+' observed opening<br><b>'+
    (delta>0?'Deliver '+delta:delta?'Pick up '+(-delta):'No move')+' · '+s.end+' planned bikes</b>'+
    '<div class="row"><button id="prevHour" aria-label="Previous hour">−</button>'+ $('time').textContent+'<button id="nextHour" aria-label="Next hour">+</button></div>'+
    table(['Hourly trips','Completed','Forecast'],[['Arrivals',oa,fmt(a)],['Departures',od,fmt(d)]])+
    chart('Projected bikes · top line = capacity',4,5,s.capacity,key(blue,'Before')+key(green,'After'))+
    table(['Simulation','Before','After'],[['Bikes at hour end',fmt(before),fmt(after)],['Missed rentals / day',fmt(s.before[0]),fmt(s.after[0])],['Blocked returns / day',fmt(s.before[1]),fmt(s.after[1])]])+
    '<p>Hourly paths use mean departures first. Daily losses average stochastic draws.</p>'+
    [1,0].map(i=>chart((i?'Arrivals':'Departures')+' · trips/hour',i+2,i,Math.ceil(Math.max(1,...s.hours.flatMap(r=>[r[i],r[i+2]]))),flows)).join('')
  $('back').onclick=()=>{selected=null;draw();openTab(0);$('tabs').firstElementChild.focus()}
  for(const [id,step] of [['prevHour',-1],['nextHour',1]])$(id).onclick=()=>{
    $('hour').value=(h+step+24)%24;tick();$(id).focus({preventScroll:true})
  }
  for(const el of document.querySelectorAll('.plot'))el.onclick=e=>{
    $('hour').value=Math.round((e.offsetX*298/el.clientWidth-30)/11);tick()
  }
}

function bars(rows,format=fmt,max=Math.max(.001,...rows.map(x=>x[1]))){
  return rows.map(([label,v,c=green])=>'<div class="metric">'+label+'<b>'+format(v)+'</b></div><div class="track"><div style="width:'+100*v/max+'%;background:'+c+'"></div></div>').join('')
}
function render(params,objective,source){
  const r=result,b=r.physical_and_costs
  shown.clear()
  $('routes').innerHTML='Day-start · Schematic routes · numbered stops '+r.routes.map(v=>{
    shown.add(v.vehicle)
    return '<label style="color:'+colors[v.vehicle]+'"><input type="checkbox" checked value="'+v.vehicle+'">V'+(v.vehicle+1)+'</label>'
  }).join('')
  $('routes').onchange=e=>{shown[e.target.checked?'add':'delete'](+e.target.value);draw()}
  const prior=[0,1].map(i=>r.stations.reduce((sum,s)=>sum+s.before[i],0))
  const before=prior[0]+prior[1],after=b.R+b.T
  const delta=x=>Math.abs(x)<.005?'0.00 change in':fmt(Math.abs(x))+(x>=0?' fewer':' more')
  const proof=r.certified?'Proven optimal within the selected range.':r.fleet_separated?
    'Fleet size proven. A cheaper route may exist.':'Best fleet found so far. A different fleet may cost less.'
  const percent=r.baseline?fmt(100*r.benefit/r.baseline)+'%':'No baseline cost'
  $('snapshot').hidden=false
  $('snapshot').title=objective+' · '+r.city+' · '+r.date
  $('snapshot').textContent=usd(r.benefit)+' modeled benefit · '+delta(before-after)+' failures ›'
  $('snapshot').onclick=()=>{selected=null;panel('results',true);openTab(0);draw()}
  $('plan').innerHTML='<h2>Daily plan</h2><b>'+objective+'</b><p>'+r.city+' · '+r.date+' · '+source+'</p>'
  $('overview').innerHTML='<div class="hero">Modeled daily benefit<strong>'+usd(r.benefit)+' <small>'+percent+'</small></strong>'+
    r.fleet+(r.fleet===1?' vehicle':' vehicles')+' recommended · '+r.used+' dispatched</div>'+
    '<p>Includes assumed penalties. Actual savings are unknown.</p>'+
    '<div class="stats">'+[[b.station_pickups,'Collected'],[b.station_deliveries,'Delivered'],[b.S,'From depot']].map(([v,k])=>'<div><b>'+v+'</b>'+k+'</div>').join('')+'</div>'+
    '<p>'+params.stock+' bikes in depot reserve at day-start.</p>'+
    '<h3>'+delta(before-after)+' unmet requests per day</h3>'+
    table(['Expected','Without','With'],[['Missed rentals',fmt(prior[0]),fmt(b.R)],['Blocked returns',fmt(prior[1]),fmt(b.T)],['Total',fmt(before),fmt(after)]])+
    '<p>'+delta(prior[0]-b.R)+' missed rentals · '+delta(prior[1]-b.T)+' blocked returns</p>'+
    '<h3>Modeled daily cost</h3>'+bars([['Without redistribution',r.baseline,gray],['With redistribution',r.total]],usd)+
    '<h3>Cost by available fleet size</h3>'+bars(r.fleet_comparison.map(x=>[x.fleet+(x.fleet===1?' vehicle':' vehicles'),x.total,x.fleet===r.fleet?green:gray]),usd)+'<p>'+proof+'</p>'
  $('trips').innerHTML='<h3>Schematic routes · '+r.limit+' min cap</h3>'+
    (r.routes.length?'<label for="truck">Dispatched vehicle</label> <select id="truck">'+r.routes.map(v=>'<option>Vehicle '+(v.vehicle+1)+'</option>').join('')+'</select><div id="itinerary"></div>':'No vehicles dispatched.')
  if(r.routes.length){
    $('truck').onchange=()=>{
      const v=r.routes[$('truck').selectedIndex],slack=r.limit-v.minutes
      $('itinerary').innerHTML='<h3>'+fmt(v.km)+' km · '+fmt(v.minutes)+' min</h3>'+
        bars([['Peak load '+v.peak+' / '+r.Q+' bikes',v.peak/r.Q],['Time used',v.minutes/r.limit]],v=>fmt(v*100)+'%',1)+
        '<p class="'+(slack<10?'warn':'')+'">'+(slack<10?'Tight route · ':'')+fmt(slack)+' min slack after '+r.buffer+' min reserve</p>'+
        table(['Stop','Pick up','Deliver','On board'],r.stops.filter(x=>x.vehicle===v.vehicle).map(x=>[x.seq+' '+x.name,x.pickup,x.delivery,x.departure]))
    }
    $('truck').onchange()
  }
  $('technical').innerHTML='<h3>Search quality</h3>'+proof+'<p>Overall gap '+fmt(100*(r.total-r.lower)/Math.max(.00001,r.total))+'% '+info('Gap','Possible cost reduction relative to the best plan using lower bounds. Competing sizes cannot be ruled out.')+' · Competing sizes '+(r.competing.join(', ')||'none')+'</p>'+
    table(['Fleet','Cost','Gap','Solver'],r.fleet_comparison.map(x=>[x.fleet,usd(x.total),fmt(100*x.gap)+'%',x.status==='not_run'?'Heuristic':x.status]))+
    (b.validated?'Plan validated':'Check feasibility')+' · '+b.depot_end+' depot bikes at close'+
    '<h3>Applied settings</h3>'+[r.model,r.travel,r.mode].join(' · ')+'<p>'+params.min_fleet+'–'+params.max_fleet+' vehicles · '+params.Q+' bikes each · '+params.stock+' reserve bikes · '+params.buffer+' min buffer · '+fmt(params.service_target*100)+'% soft service target</p>'+
    '<h3>Illustrative daily costs</h3>'+bars([['Operations',b.operator],['Service penalties',b.service,orange],['Depot preference',b.depot_penalty,blue]],usd)+
    table(['Component','Rate','Cost'],['availability','dispatch','mileage','labor','handling','depot_penalty','rental_penalty','return_penalty','floor_penalty'].map((k,i)=>{
      const [id,label,unit]=sliders[i+2]
      return [label+' ('+unit+')',params.rates[id],usd(b[k])]
    }))+
    '<p>Only positive shortfall cost activates the soft target.</p><h3>How to read the estimates</h3>'+
    'Weather-free hourly demand forecasts use historical data. Completed trips omit requests that could not be served. Hourly inventory uses average departures before arrivals. Daily failures average simulated scenarios.'+
    '<p>Moves happen at day-start. Registered docks may exceed usable capacity. Depots are hypothetical, roads reflect contemporary estimates and lines show stop order only.</p>'
  openTab(0)
}
const packaged=document.body.dataset.release==='true'
fetch(packaged?'demo.json':'/api/catalog').then(r=>r.json()).then(data=>{
  if(packaged)release=data
  defaults=data.defaults;options=data.options;reset();$('run').disabled=false;calculate()
}).catch(()=>{$('status').textContent='Catalog unavailable · Check server and reload'})
