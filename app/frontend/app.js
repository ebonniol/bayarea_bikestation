const $ = id => document.getElementById(id)
const map = L.map('map',{zoomSnap:.25,maxZoom:19}).setView([37.78,-122.41],13)
const overlay = L.layerGroup().addTo(map)
const street = L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{
  attribution:'© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'})
const satellite = L.tileLayer('https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/MODIS_Terra_CorrectedReflectance_TrueColor/default/2015-08-25/GoogleMapsCompatible_Level9/{z}/{y}/{x}.jpg',{
  maxNativeZoom:9,attribution:'NASA GIBS · Terra MODIS · 25 Aug 2015 · coarse imagery'})
for(const base of [street,satellite]) base.on('tileerror',()=>{
  if(map.hasLayer(base)) $('tiles').textContent='Some tiles unavailable · Station coordinates remain active'
})
$('layer').onchange=()=>{
  street.remove(); satellite.remove(); $('tiles').textContent=''
  ;[street,satellite][$('layer').selectedIndex]?.addTo(map)
}
$('layer').onchange()
const narrow=()=>matchMedia('(max-width:1000px)').matches
function panel(id,open){
  $(id).hidden=!open
  if(open && narrow()) $(id==='results'?'settings':'results').hidden=true
  map.invalidateSize()
}
for(const [button,id] of [['toggle','settings'],['show','results'],['hide','results']])
  $(button).onclick=()=>panel(id,$(id).hidden)
panel('settings',!narrow()); panel('results',!narrow())

const labels={min_fleet:'Minimum fleet',max_fleet:'Maximum fleet',Q:'Bikes per vehicle',stock:'Depot bikes',
  service_target:'Soft target (0-1)',fixed_vehicle_cost_per_day:'Available / day',dispatch_cost_per_vehicle:'Dispatch / truck',
  cost_per_km:'Distance / km',labor_cost_per_hour:'Labor / hour',optional_handling_cost_per_event:'Handling / event',
  penalty_per_unfulfilled_rental:'Missed rental',penalty_per_unfulfilled_return:'Blocked return',
  penalty_per_initial_depot_bike:'Depot / bike',shortfall_cost:'Service shortfall'}
const bounds={min_fleet:[0,4],max_fleet:[0,4],Q:[1,40],stock:[0,40],service_target:[0,1]}
for(const [key,label] of Object.entries(labels)){
  const [min,max]=bounds[key]||[0,10000]
  const group={min_fleet:'Fleet & service',fixed_vehicle_cost_per_day:'Illustrative costs · USD',penalty_per_unfulfilled_rental:'Penalties · USD per unit'}[key]
  const hint=key==='service_target'?'Only weighted when shortfall penalty is positive':label+' · '+min+' to '+max
  $('fields').insertAdjacentHTML('beforeend',(group?'<h3>'+group+'</h3>':'')+
    '<label title="'+hint+'">'+label+'<input required id="'+key+'" type="number" min="'+min+'" max="'+max+'" step="'+(max===10000||max===1?'any':1)+'"></label>')
}
let defaults, options, result, selected, generation=0, controller
const setOptions=(id,list,value)=>{
  $(id).replaceChildren(...[...new Set(list)].map(v=>new Option(v,v)))
  if(list.includes(value)) $(id).value=value
}
function dates(value){
  setOptions('date',options.filter(([c,m])=>c===$('city').value&&m===$('model').value).map(r=>r[2]),value)
}
for(const id of ['city','model']) $(id).onchange=()=>dates($('date').value)
function preset(){
  const rates={...defaults.rates,...[{}, {penalty_per_unfulfilled_rental:20,penalty_per_unfulfilled_return:20,shortfall_cost:25},
    {penalty_per_unfulfilled_rental:1,penalty_per_unfulfilled_return:1},{penalty_per_initial_depot_bike:100}][$('preset').selectedIndex]}
  for(const k in rates) $(k).value=rates[k]
}
$('preset').onchange=preset
function reset(){
  setOptions('city',options.map(r=>r[0]),defaults.city)
  for(const k in defaults) if(k!=='rates') $(k).value=defaults[k]
  dates(defaults.date); $('preset').selectedIndex=0; preset()
  $('max_fleet').setCustomValidity('')
}
function dirty(){
  generation++; controller?.abort()
  $('status').textContent='Settings changed · Calculate to update the displayed plan'
  $('max_fleet').setCustomValidity(+$('min_fleet').value>+$('max_fleet').value?'Maximum below minimum':'')
}
$('reset').onclick=()=>{reset();dirty()}
$('planner').oninput=e=>{
  if(['hour','layer'].includes(e.target.id))return
  if(e.target.id in defaults.rates) $('preset').selectedIndex=4
  dirty()
}
async function calculate(e){
  e?.preventDefault()
  const params=structuredClone(defaults)
  for(const k in params) if(k!=='rates') params[k]=typeof params[k]==='number'?+$(k).value:$(k).value
  for(const k in params.rates) params.rates[k]=+$(k).value
  const id=++generation
  controller?.abort(); controller=new AbortController()
  if(narrow()){panel('settings',false);panel('results',false)}
  let seconds=0
  const progress=()=>{if(id===generation)$('status').textContent='Planning · '+seconds+++' s elapsed · Previous results retained'}
  progress()
  const timer=setInterval(progress,1000)
  try{
    const response=await fetch('/api/plan',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(params),signal:controller.signal})
    const data=await response.json()
    if(id!==generation)return
    if(!response.ok)throw Error(response.status===422?'Check scenario inputs':data.detail)
    result=data.result; selected=null
    $('status').textContent=data.source+' · '+result.city+' · '+result.date+' · '+result.mode+' · '+fmt(result.runtime)+' s solve'
    render(); draw(); fit()
  }catch(err){if(id===generation)$('status').textContent='Unable to plan · '+err.message}
  finally{clearInterval(timer)}
}
$('planner').onsubmit=calculate
const fmt=x=>Number(x).toFixed(2), usd=x=>'$'+fmt(x)
const table=(head,rows)=>'<table><thead><tr>'+head.map(x=>'<th>'+x+'</th>').join('')+'</tr></thead><tbody>'+
  rows.map(row=>'<tr>'+row.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</tbody></table>'
const colors=['#6941cd','#008372','#d62065','#875224']
function fit(){
  if(result) map.fitBounds(result.stations.map(s=>s.xy),{paddingTopLeft:[44,65],paddingBottomRight:[44,170]})
}
$('fit').onclick=fit
function pin(xy,text,color,title){
  return L.marker(xy,{title,icon:L.divIcon({className:'',iconSize:[29,29],
    html:'<div class="pin" style="background:'+color+'">'+text+'</div>'})}).addTo(overlay).bindTooltip(title)
}
function draw(){
  overlay.clearLayers()
  const h=+$('hour').value
  $('time').textContent=String(h).padStart(2,'0')+':00'
  if(!result)return
  for(const r of result.routes){
    const path=result.stops.filter(e=>e.vehicle===r.vehicle).map(e=>[e.lat,e.lon])
    L.polyline(path,{color:colors[r.vehicle],weight:4,dashArray:'8 5'}).addTo(overlay)
  }
  for(const s of result.stations){
    const d=s.end-s.start, stop=result.stops.find(e=>e.node===s.id)
    const title=s.name+' · '+s.start+'/'+s.capacity+' opening · '+fmt(s.hours[h][5])+' projected end of hour · '+fmt(s.before[0])+' missed rentals / '+fmt(s.before[1])+' blocked returns before'
    const label=stop?(d>0?'+':'')+d+'<sub style="background:'+colors[stop.vehicle]+'">'+stop.seq+'</sub>':'·'
    pin(s.xy,label,s.before[0]>=s.before[1]?'#1261a2':'#ba500f',title).on('click',()=>{
      selected=s; detail();panel('results',true);map.panTo(s.xy)
    })
  }
  pin(result.depot,'D','#143340','Hypothetical depot · '+result.stock+' bikes')
  detail()
}
$('hour').oninput=draw
function detail(){
  const s=selected,h=+$('hour').value
  if(!s){$('detail').innerHTML='<p>Select a station for hourly detail</p>';return}
  const [d,a,od,oa,before,after]=s.hours[h]
  const line=(i,color)=>'<polyline fill="none" stroke="'+color+'" stroke-width="2.5" points="'+s.hours.map((r,j)=>[j*11,80-76*r[i]/s.capacity].join(',')).join(' ')+'"/>'
  $('detail').innerHTML='<h2>'+s.name+'</h2>'+s.capacity+' registered docks · '+s.start+' observed -> '+s.end+' planned bikes<br><b>'+
    (s.end>s.start?'Deliver '+(s.end-s.start):s.end<s.start?'Collect '+(s.start-s.end):'No move')+'</b>'+
    table([h+':00','Observed','Forecast'],[['Arrivals',oa,fmt(a)],['Departures',od,fmt(d)]])+
    '<small>End-of-hour projection · 00-23 h<br>Gray without moves · Green with plan</small><svg viewBox="-2 0 258 86"><path stroke="#ccc" d="M'+h*11+' 0v82"/>'+line(4,'#8997a5')+line(5,'#008372')+'</svg>'+
    table(['Simulation','Before','After'],[['Bikes at hour end',fmt(before),fmt(after)],['Missed rentals / day',fmt(s.before[0]),fmt(s.after[0])],['Blocked returns / day',fmt(s.before[1]),fmt(s.after[1])]])+
    '<p>Hourly paths use mean departures first. Daily losses average stochastic draws.</p>'
}
function render(){
  const r=result,b=r.physical_and_costs
  const proof=r.certified?'Proven optimal within range':(r.fleet_separated?'Fleet size certified · ':'Fleet uncertain · ')+'Best known feasible'
  $('summary').innerHTML='<h2>Daily plan</h2><p>'+[r.city,r.date,r.model,r.travel,r.mode].join(' · ')+'</p><b>'+r.fleet+' available · '+r.used+' dispatched</b>'+
    table(['Modeled cost','USD'],[['No redistribution',usd(r.baseline)],['With plan',usd(r.total)],['Net benefit',usd(r.benefit)]])+
    '<p>Illustrative penalties and expenses · Modeled benefit is not profit.</p>'+
    '<details><summary>Cost breakdown</summary>'+table(['Component','USD'],['availability','dispatch','mileage','labor','handling','rental_penalty','return_penalty','floor_penalty','depot_penalty'].map(k=>[k.replace('_',' '),usd(b[k])]))+'</details>'+
    '<h3>Expected daily service</h3>'+fmt(b.R)+' missed rentals · '+fmt(b.T)+' blocked returns<br>'+b.station_pickups+' collected · '+b.station_deliveries+' delivered<br>'+b.S+' depot bikes loaded · '+b.depot_end+' left at close'+
    '<h3>Fleet comparison</h3>'+proof+'<br>Overall gap '+fmt(100*(r.total-r.lower)/Math.max(.00001,r.total))+'% · Competing sizes '+(r.competing.join(', ')||'none')+
    table(['Fleet','Cost','Gap','Solver'],r.fleet_comparison.map(x=>[x.fleet,usd(x.total),fmt(100*x.gap)+'%',x.status]))+
    '<p>not_run = heuristic only. Time limits can leave uncertainty.</p><h3>Schematic routes · '+r.limit+' min cap</h3>'+
    (r.routes.map(v=>{
      const slack=r.limit-v.minutes
      return '<b style="color:'+colors[v.vehicle]+'">Vehicle '+(v.vehicle+1)+'</b> · '+fmt(v.km)+' km · '+fmt(v.minutes)+' min<p class="'+(slack<10?'warn':'')+'">'+(slack<10?'Tight route · ':'')+fmt(slack)+' min slack after '+r.buffer+' min reserve</p><details><summary>'+v.stops+' stops · Peak '+v.peak+'/'+r.Q+' bikes</summary>'+
        table(['Sequence','In','+/-','Out'],r.stops.filter(x=>x.vehicle===v.vehicle).map(x=>[x.seq+' '+x.name,x.arrival,x.pickup-x.delivery,x.departure]))+'</details>'
    }).join('')||'No dispatch')
}
fetch('/api/catalog').then(r=>r.json()).then(data=>{
  defaults=data.defaults;options=data.options;reset();calculate()
}).catch(()=>{$('status').textContent='Catalog unavailable · Check server and reload'})
