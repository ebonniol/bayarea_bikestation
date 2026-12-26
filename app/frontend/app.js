const $ = id => document.getElementById(id)
const map = L.map('map',{zoomControl:false,zoomSnap:.25,maxZoom:19}).setView([37.78,-122.41],13)
const overlay = L.layerGroup().addTo(map)
map.attributionControl.addAttribution('© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a> · <a href="https://routing.openstreetmap.de/about.html">OSRM</a> · <a href="https://www.openstreetmap.org/fixthemap">Fix the map</a>')
const street = L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{
  maxZoom:19})
const satellite = L.tileLayer('https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/MODIS_Terra_CorrectedReflectance_TrueColor/default/2015-08-25/GoogleMapsCompatible_Level9/{z}/{y}/{x}.jpg',{
  maxNativeZoom:9,attribution:'NASA EOSDIS GIBS · Terra MODIS · 25 Aug 2015 · coarse imagery'})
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
  for(const [button,target] of [['toggle','settings'],['show','results']])$(button).setAttribute('aria-expanded',!$(target).hidden)
  map.invalidateSize({pan:false}); requestAnimationFrame(()=>{if(result){draw();fit()}})
}
for(const [button,id] of [['toggle','settings'],['show','results'],['hide','results']])
  $(button).onclick=()=>panel(id,$(id).hidden)

function info(label,message){
  return '<button type="button" class="info" aria-label="About '+label+'" data-help="'+message+'">i</button>'
}
let delay
function dismiss(){clearTimeout(delay);$('tip').hidden=true}
function explain(el){
  dismiss()
  const box=el.getBoundingClientRect(),tip=$('tip')
  tip.textContent=el.dataset.help
  if(el.parentElement.id==='helpSlot'||el.previousElementSibling?.htmlFor==='preset')tip.textContent+=' '+[
    'Balanced restores default rates.',
    'Service charges $20 per failure and $25 per shortfall unit.',
    'Operating charges $1 per failure.',
    'Depot charges $100 per issued bike.',
    'Custom uses your edited rates.'
  ][$('preset').selectedIndex]
  tip.hidden=false
  tip.style.left=Math.max(6,Math.min(innerWidth-tip.offsetWidth-6,box.left-40))+'px'
  tip.style.top=(box.bottom+tip.offsetHeight+8>innerHeight?box.top-tip.offsetHeight-5:box.bottom+5)+'px'
}
document.addEventListener('pointerover',e=>{
  if(e.target.dataset.help && e.pointerType==='mouse')delay=setTimeout(()=>explain(e.target),400)
})
document.addEventListener('pointerout',e=>{if(e.target.dataset.help&&e.pointerType==='mouse')dismiss()})
document.addEventListener('focusin',e=>e.target.dataset.help?explain(e.target):dismiss())
document.addEventListener('click',e=>e.target.dataset.help?explain(e.target):dismiss())
document.addEventListener('scroll',dismiss,true)
document.addEventListener('keydown',e=>{if(e.key==='Escape')dismiss()})

const title=(id,label,help)=>'<label for="'+id+'">'+label+'</label>'+info(label,help)
function choice(id,label,help,values=[],seg=false){
  const options=values.map(([v,t])=>'<option value="'+v+'">'+t+'</option>').join('')
  return '<div class="field">'+title(id,label,help)+'<select '+(seg?'hidden':'')+' id="'+id+'">'+options+'</select>'+
    (seg?'<div class="seg">'+values.map(([v,t])=>'<button type="button" data-key="'+id+'" data-value="'+v+'">'+t+'</button>').join('')+'</div>':'')+'</div>'
}
$('scenario').innerHTML=choice('city','City','Select one network. Changing city updates eligible dates.')+
  choice('date','Planning day','Historical local day. Only dates with complete openings are available.')+
  choice('model','Forecast','Weather-free hourly trips. Hurdle separates activity from volume. Poisson uses historical counts. Switching changes demand and risk.',[['hurdle','Hurdle'],['poisson_history','Poisson history']])+
  choice('preset','Optimization objective','Replaces all USD rates. Service raises failure costs and weights shortfalls. Operating lowers missed flow costs. Depot discourages loading without banning it.',
  ['Balanced economics','Customer service priority','Minimize operating expenses','Minimize depot usage','Custom'].map(x=>[x,x]))
$('preset').lastChild.disabled=true
$('objective').innerHTML=$('preset').innerHTML
$('helpSlot').append($('preset').previousElementSibling.cloneNode(true))
$('objective').onchange=()=>{
  $('preset').selectedIndex=$('objective').selectedIndex
  preset();dirty()
}
const sliders=[
 ['Q','Vehicle capacity','bikes',1,40,1,'Larger loads allow more transfers per vehicle. Route time still applies.'],
 ['stock','Depot reserve inventory','bikes',0,40,1,'More starting stock allows more depot issues. It need not all be used.'],
 ['fixed_vehicle_cost_per_day','Availability','$/vehicle-day',0,200,5,'Larger values discourage retaining vehicles, even idle ones.'],
 ['dispatch_cost_per_vehicle','Dispatch','$/vehicle',0,100,1,'Higher charges discourage sending out each truck.'],
 ['cost_per_km','Distance','$/km',0,5,.05,'Higher rates favor shorter trips using the chosen distance matrix.'],
 ['labor_cost_per_hour','Labor','$/hour',0,100,1,'Higher rates favor less time driving and handling bikes.'],
 ['optional_handling_cost_per_event','Handling','$/event',0,10,.25,'Higher rates discourage repeated loading and unloading.'],
 ['penalty_per_initial_depot_bike','Depot issue','$/bike',0,100,1,'Higher rates favor direct transfers over loading depot stock.'],
 ['penalty_per_unfulfilled_rental','Missed rental','$/trip',0,50,.5,'Higher penalties favor inventory where rentals may fail.'],
 ['penalty_per_unfulfilled_return','Blocked return','$/trip',0,50,.5,'Higher penalties favor free docks where returns may fail.'],
 ['shortfall_cost','Service shortfall','$/unit',0,100,1,'Higher weights penalize summed service deficits. One unit is 100 percentage points. Zero disables the target.'],
 ['service_target','Soft target','%',0,100,1,'A higher goal increases potential deficits. Only a positive shortfall penalty affects the objective. Service is never guaranteed.']
]
function slider([id,label,unit,min,max,step,help]){
  const rate=unit.startsWith('$'),target=id==='service_target'
  return '<div class="field">'+title(id,label,unit+'. '+help+(rate?' Illustrative. Type up to 10000.':''))+
    '<input required type="number" id="'+id+'" min="'+min+'" max="'+(rate?10000:max)+'" step="'+(rate||target?'any':1)+'"> '+unit+
    '<input aria-label="'+label+' '+unit+'" type="range" id="slide_'+id+'" min="'+min+'" max="'+max+'" step="'+step+'"></div>'
}
const fleet=['min_fleet','max_fleet'].map((id,i)=>title(id,i?'Maximum':'Minimum',i?'Vehicles available. Raising the ceiling adds fleet choices and search time.':'Vehicles available. Raising the floor excludes smaller fleets and can force idle cost.')+'<output id="'+id+'_out"></output>').join(' ')+
  ' vehicles<div class="dual">'+['min','max'].map(x=>'<input aria-label="'+x+' fleet" type="range" id="'+x+'_fleet" min="0" max="4">').join('')+'</div>'
const groups=[
 ['Fleet configuration',fleet],
 ['Depot and vehicle capacity',sliders.slice(0,2).map(slider).join('')],
 ['Operating costs',sliders.slice(2,8).map(slider).join('')],
 ['Customer service penalties',sliders.slice(8).map(slider).join('')+'<p>Soft target only affects cost with a positive shortfall penalty.</p>'],
 ['Route constraints',choice('travel','Travel','Road uses contemporary travel estimates. Straight-line distances ignore road barriers. Lines show order only.',[['road','Road matrix'],['geodesic','Straight line']])+choice('buffer','Time reserve','Minutes withheld from 150 per route. More reserve leaves less planning time for stops.',[0,10,15].map(x=>[x,x+' min']),true)],
 ['Solver configuration',choice('mode','Search','Fast uses heuristics. Standard and Thorough add 1 and 12 seconds of exact search per positive fleet. Longer searches can improve plans without proving optimality.', ['fast','standard','thorough'].map(x=>[x,x]),true)]
]
$('fields').innerHTML=groups.map(([name,body])=>'<details><summary>'+name+'</summary>'+body+'</details>').join('')
function mode(advanced){
  $('model').parentElement.hidden=!advanced
  $('basic').setAttribute('aria-pressed',!advanced)
  $('advanced').setAttribute('aria-pressed',advanced)
  $('basic').classList.toggle('active',!advanced);$('advanced').classList.toggle('active',advanced)
  Array.from($('fields').children).forEach((el,i)=>{el.hidden=!advanced&&i>1;el.open=!advanced||i===0})
}
$('basic').onclick=()=>mode(false);$('advanced').onclick=()=>mode(true);mode(false)
function sync(){
  $('objective').selectedIndex=$('preset').selectedIndex
  for(const [id] of sliders)$('slide_'+id).value=$(id).value
  for(const id of ['min_fleet','max_fleet'])$(id+'_out').value=$(id).value
  const equal=$('min_fleet').value===$('max_fleet').value
  $('min_fleet').style.transform=equal?'translateY(-7px)':''
  $('max_fleet').style.transform=equal?'translateY(7px)':''
  for(const el of document.querySelectorAll('[data-key]'))el.setAttribute('aria-pressed',$(el.dataset.key).value===el.dataset.value)
}
$('fields').onclick=e=>{
  const {key,value}=e.target.dataset
  if(key){$(key).value=value;sync();dirty()}
}
$('planner').addEventListener('invalid',e=>{
  panel('settings',true)
  if(e.target.closest('details')){mode(true);e.target.closest('details').open=true}
},true)

let release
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
  sync()
}
$('preset').onchange=preset
function reset(){
  setOptions('city',options.map(r=>r[0]),defaults.city)
  for(const k in defaults) if(k!=='rates') $(k).value=defaults[k]
  $('service_target').value=defaults.service_target*100; dates(defaults.date); $('preset').selectedIndex=0; preset()
  $('max_fleet').setCustomValidity('')
}
function dirty(){
  generation++; controller?.abort()
  $('objective').selectedIndex=$('preset').selectedIndex
  $('strip').classList.add('pending')
  if(result)$('snapshot').textContent='Previous plan · '+$('snapshot').title
  $('status').textContent='Unapplied changes · Optimize to use new settings or a cached plan'
  $('max_fleet').setCustomValidity(+$('min_fleet').value>+$('max_fleet').value?'Maximum below minimum':'')
}
$('reset').onclick=()=>{reset();dirty()}
$('planner').oninput=e=>{
  if(!defaults)return
  const id=e.target.id.replace(/^slide_/,'')
  if(e.target.id!==id)$(id).value=e.target.value
  if(+$('min_fleet').value>+$('max_fleet').value)$(id).value=$(id==='min_fleet'?'max_fleet':'min_fleet').value
  sync()
  if(id in defaults.rates) $('preset').selectedIndex=4
  dirty()
}
async function calculate(e){
  e?.preventDefault()
  const params=structuredClone(defaults)
  for(const k in params) if(k!=='rates') params[k]=typeof params[k]==='number'?+$(k).value:$(k).value
  params.service_target/=100
  for(const k in params.rates) params.rates[k]=+$(k).value
  const objective=$('preset').value
  const initial=!result
  const id=++generation
  controller?.abort(); controller=new AbortController()
  if(narrow()){panel('settings',false);panel('results',false)}
  let seconds=0
  const progress=()=>{if(id===generation)$('status').textContent='Planning · '+seconds+++' s elapsed · Previous results retained'}
  progress()
  const timer=setInterval(progress,1000)
  const controllerForRequest=controller
  const deadline=setTimeout(()=>controllerForRequest.abort(),100000)
  try{
    const isExample=release&&JSON.stringify(params)===JSON.stringify(defaults)
    const response=isExample?null:await fetch((release?.api||'')+'/api/plan',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(params),signal:controller.signal})
    const data=isExample?{source:'Precomputed',result:release.result}:await response.json()
    if(id!==generation)return
    if(response&&!response.ok)throw Error(response.status===422?'Unsupported scenario or invalid settings':data.detail)
    result=data.result; selected=null
    $('strip').classList.remove('pending')
    $('search').value='';$('matches').hidden=true
    playback(false)
    panel('settings',false);panel('results',!narrow()||!initial)
    $('status').textContent=data.source+' · '+result.city+' · '+result.date+' · '+result.mode+' · '+fmt(result.runtime)+' s solve'
    render(params,objective,data.source); draw(); fit()
  }catch(err){
    if(id===generation){
      $('status').textContent='Unable to plan · '+(err.name==='AbortError'?'Request timed out':err.message)
      if(release){
        $('status').textContent+=' · Previous plan retained. Reset for precomputed example.'
        $('strip').classList.add('pending')
      }
    }
  }finally{clearTimeout(deadline);clearInterval(timer)}
}
$('planner').onsubmit=calculate
const fmt=x=>Number(x).toFixed(2), usd=x=>'$'+fmt(x)
const table=(head,rows)=>'<table><thead><tr>'+head.map(x=>'<th>'+x+'</th>').join('')+'</tr></thead><tbody>'+
  rows.map(row=>'<tr>'+row.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</tbody></table>'
const colors=['#6941cd','#008372','#d62065','#875224']
