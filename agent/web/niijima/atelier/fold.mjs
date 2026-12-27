import {groups,albumSearch,isPrivateTerm} from './album.mjs'
// Display only. Keep the complete code for all lookups, titles and exports.
const splitCode=/^([A-Z]+)(\d{3})_(\d{3})$/
function idLabel(code){
 const label=el('span','printID')
 label.setAttribute('aria-hidden','true')
 const match=splitCode.exec(code)
 if(!match){label.textContent=code;return label}
 const [,prefix,series,variant]=match
 label.append(el('span','seriesLetters',prefix),el('span','seriesNumber',series),
              el('span','variantNumber',variant))
 return label
}
function searchCode(query){
 return query.replace(/\b([a-z]+)\s*(\d{1,3})(?:\s*[·_./-]\s*|\s+)(\d{3})\b/gi,
   (_,prefix,series,variant)=>prefix+series.padStart(3,'0')+'_'+variant)
}
const el=(tag,cls,txt='')=>{const e=document.createElement(tag);e.className=cls;e.textContent=txt;return e}
const btn=cls=>{const b=el('button',cls);b.type='button';return b}
export function createFolio({album,sheet,search,choose,finish,thumbnail,caption,info,restoreCaption,active,aliases}){
 let cache,shown=[],filter,canFollow=true
 function build(rows){
   const series=new Map()
   for(const item of rows){
     const key=item.seriesId??item.id
     if(!series.has(key))series.set(key,[])
     series.get(key).push(item)
   }
   const bins=[...series.values()].map(items=>({items,cover:items[0],key:items[0].id,kind:items[0].kind}))
   const lookup=new Map()
   for(const bin of bins)for(const v of bin.items)lookup.set(v,bin)
   // Default clothes first, then the original SSR and birthday series order.
   const privateBins=bins.filter(g=>g.kind==='私服').concat(
     bins.filter(g=>g.kind!=='私服'&&g.items[0].privateType!=null))
   return {rows,bins,privateBins,lookup,strip:bins.map(g=>g.cover)}
 }
 function reel(rows,value){
   if(cache?.rows!==rows)cache=build(rows)
   const bin=cache.lookup.get(value)
   if(bin.cover!==value){bin.cover=value;cache.strip=cache.bins.map(g=>g.cover)}
   return cache.strip
 }
 function close(){dismiss();canFollow=true;sheet.scrollTop=0}
 function showImage(b,item){
   if(b.albumItem===item)return
   b.albumItem=item;b.setAttribute('aria-label',caption(item))
   b.dataset.code=item.code.toUpperCase()
   b.classList.toggle('longID',splitCode.test(b.dataset.code))
   // The button remains a fixed hit target. Its child owns all visual motion.
   const photo=el('span','printFace')
   thumbnail(photo,item)
   photo.append(idLabel(b.dataset.code))
   b.replaceChildren(photo)
 }
 function card(bin,box){
   const many=bin.items.length>1
   const b=btn(many?'stacked':'single')
   b.style.setProperty('--order',Math.min(shown.length,32))
   if(many){
     b.setAttribute('aria-expanded','false');b.setAttribute('aria-controls','openPrints')
   }
   b.onclick=e=>{
     dismiss()
     if(many)expand(bin,b,e.detail===0)
     choose(b.albumItem)
     if(!many)finish()
   }
   b.onfocus=()=>info(b.albumItem);b.onblur=()=>info(active().outfit)
   shown.push({bin,b});box.append(b)
 }
 function populate(){
   const current=active(),rows=current.idol.outfits
   if(cache?.rows!==rows)reel(rows,current.outfit)
   const query=searchCode(search.value.trim())
   const privateSearch=query.split(/\s+/).some(isPrivateTerm)
   filter=albumSearch(query,aliases)
   dismiss();shown=[];canFollow=!query
   sheet.replaceChildren();sheet.style.gridTemplateRows='';sheet.scrollTop=0
   for(const cat of groups.dress){
     // Search has one result per series. Prefer its original shelf unless
     // the query explicitly asks for private outfits.
     if(privateSearch&&cat!=='私服')continue
     const source=cat==='私服'&&(!query||privateSearch)?cache.privateBins:cache.bins.filter(g=>g.kind===cat)
     const bins=source.filter(g=>g.items.some(filter))
     if(!bins.length)continue
     const band=el('section','band'),box=el('div','collection')
     band.append(el('h3','',cat),box)
     bins.forEach(bin=>card(bin,box))
     sheet.append(band)
   }
   mark(current.outfit)
 }
 let open=null
 function cancelLeave(){
   if(!open?.leave)return
   clearTimeout(open.leave.timer)
   open.leave=null
 }
 // Use one uninterrupted area for the entire fan, including spaces between
 // photos. Child enter/leave events can fire without physical mouse motion.
 function distanceFromFan(x,y){
   const {panel,pad}=open
   const {left,right,top,bottom}=panel.getBoundingClientRect()
   return Math.hypot(Math.max(0,left-pad-x,x-right-pad),Math.max(0,top-pad-y,y-bottom-pad))
 }
 function trackLeave(e){
   if(e.pointerType!=='mouse'||!open)return
   const x=e.clientX,y=e.clientY
   const distance=distanceFromFan(x,y)
   if(!distance||open.panel.contains(e.target))return cancelLeave()
   const now=performance.now()
   const state=open.leave??={last:now,remaining:1,duration:620}
   // Accumulate elapsed time even if the mouse moves along the edge.
   state.remaining-=(now-state.last)/state.duration
   state.last=now
   state.duration=620/(1+Math.min(4.4,2*distance/open.width))
   clearTimeout(state.timer)
   const finish=()=>{
     if(open?.leave!==state)return
     if(!distanceFromFan(x,y)||open.panel.contains(document.elementFromPoint(x,y)))return cancelLeave()
     dismiss()
   }
   if(state.remaining<=0)return finish()
   state.timer=setTimeout(finish,state.remaining*state.duration)
 }
 const reduced=matchMedia('(prefers-reduced-motion: reduce)')
 // Relative to the cover. The layout rect stays fixed while the prints travel.
 function spreadPrint(card,fromX,fromY,h,tilt,delay,small){
    const side=fromX>0?-1:1
    const rest={translate:'0px 0px',rotate:tilt+'deg',scale:small?'1.06':'1'}
    const stack={translate:fromX+'px '+fromY+'px',rotate:'0deg',scale:'.98'}
    Object.assign(card.style,rest)
    card.stack=stack
    if(reduced.matches)return
    card.animate([
      {...stack,opacity:.25,easing:'cubic-bezier(.28,0,.4,1)'},
      {translate:fromX*.36+'px '+(fromY*.36-h*(small?.17:.09))+'px',
       rotate:tilt+side*(small?6:4)+'deg',scale:small?'1.105':'1.03',opacity:1,
       offset:.52,easing:'cubic-bezier(.23,.66,.29,1)'},
      rest
    ],{duration:small?430:395,delay,fill:'backwards'})
 }
 function gather(panel){
    if(reduced.matches||!panel.isConnected)return panel.remove()
    panel.inert=true
    panel.removeAttribute('id')
    panel.onpointerenter=null
    // Reuse the current animated position if the pointer leaves mid-flight.
    for(const card of panel.querySelectorAll('.printFace')){
       if(!card.stack)continue
       card.animate([{}, {...card.stack,opacity:0}],{
         duration:245,easing:'cubic-bezier(.48,.02,.24,1)',fill:'forwards'
       })
    }
    const finish=panel.animate([{opacity:1,offset:.48},{opacity:0}],{duration:265,fill:'forwards'})
    finish.onfinish=()=>panel.remove()
 }
 function dismiss(){
   cancelLeave()
   if(!open)return false
   const {origin,panel}=open
   document.removeEventListener('pointermove',trackLeave,true)
   open=null
   origin.setAttribute('aria-expanded','false')
   if(panel.contains(document.activeElement))origin.focus({preventScroll:true})
   sheet.classList.remove('unpacked')
   gather(panel)
   info(active().outfit)
   return true
 }
 // Use layout coordinates, independent of the album entrance and card hover transforms.
 function relative(b,prop){
    let n=0
    for(let x=b;x&&x!==album;x=x.offsetParent)n+=x[prop]
    return n
 }
 function expand(bin,origin,keyboard){
    if(open||!origin.isConnected)return
    const panel=el('div','openPrints')
    panel.id='openPrints';panel.setAttribute('role','group');panel.setAttribute('aria-label','同版衣装')
    const face=origin.albumItem,items=bin.items
    const w=origin.offsetWidth,h=origin.offsetHeight
    const spacing=getComputedStyle(origin.parentElement)
    const dx=w+parseFloat(spacing.columnGap),dy=h+parseFloat(spacing.rowGap)
    const tracks=Math.max(1,spacing.gridTemplateColumns.split(' ').length)
    const cols=Math.min(items.length,tracks),rows=Math.ceil(items.length/cols)
    const small=rows===1&&cols<=5
    panel.classList.toggle('fan',small)
    const col=[...origin.parentElement.children].indexOf(origin)%tracks
    const x=relative(origin,'offsetLeft'),y=relative(origin,'offsetTop')-sheet.scrollTop
    const pad=Math.round(h*(small?.14:.1)),top=sheet.offsetTop+pad
    const first=Math.max(0,Math.min(tracks-cols,col-items.indexOf(face)%cols))
    const left=x-(col-first)*dx, height=(rows-1)*dy+h
    const high=sheet.offsetTop+sheet.clientHeight-height-pad
    const before=Math.max(0,Math.min(rows-1,Math.ceil((y-high)/dy)))
    const start=Math.max(top,Math.min(y-before*dy,high))
    const anchor=before*cols+col-first
    // Keep the original cover under the pointer even when spreading upwards.
    const order=Array.from(items)
    order.splice(order.indexOf(face),1)
    order.splice(Math.min(anchor,order.length),0,face)
    const anchorIndex=order.indexOf(face)
    panel.style.cssText='left:'+left+'px;top:'+start+'px;width:'+((cols-1)*dx+w)+'px;height:'+height+'px;--pad:'+pad+'px;'
    open={panel,origin,pad,width:w,scrollY:sheet.scrollTop,viewW:innerWidth,viewH:innerHeight}
    document.addEventListener('pointermove',trackLeave,true)
    panel.onpointerenter=cancelLeave
    panel.onwheel=e=>{if(e.ctrlKey||!e.deltaY)return;e.preventDefault();sheet.scrollTop+=e.deltaY*(e.deltaMode===1?16:1)}
    for(const [i,item] of order.entries()){
      const card=btn('printPick')
      showImage(card,item);card.dataset.pick=item.id
      const pos=i===anchorIndex?anchor:i
      const column=pos%cols,row=Math.floor(pos/cols)
      const t=cols===1?0:2*column/(cols-1)-1
      const arc=t*t
      const px=column*dx,py=row*dy
      const cover=item===face
      const offsetY=cover?0:small?h*(.115*arc-.075):h*(.065*arc-.033+.018*Math.sin(pos*2))
      card.style.cssText='left:'+px+'px;top:'+(py+offsetY)+'px;width:'+w+'px;height:'+h+'px'
      const photo=card.firstElementChild
      if(cover){
         card.classList.add('originPrint')
         if(small){
            photo.style.rotate=(t*5.5)+'deg'
            photo.stack={translate:'0px 0px',rotate:'0deg',scale:'1'}
            if(!reduced.matches)photo.animate([photo.stack,{rotate:photo.style.rotate,scale:'1.06'}],
                {duration:350,easing:'cubic-bezier(.23,.75,.33,1)'})
         }
      }
      else{
         const tilt=small?9*t+1.5*Math.sin(pos+1):3*t+1.6*Math.sin(pos*2)
         const distance=Math.hypot(column-anchor%cols,row-before)
         spreadPrint(photo,x-left-px,y-start-py-offsetY,h,tilt,
                     small?(distance-1)*58+i*12:Math.min(220,22*distance+row*7),small)
      }
      card.setAttribute('aria-pressed',String(item===active().outfit))
      card.onpointerenter=card.onfocus=()=>info(item)
      card.onpointerleave=card.onblur=restoreCaption
      card.onclick=()=>{
        if(item===active().outfit&&item===face){
          dismiss()
          finish()
          return
        }
        if(search.value&&!filter(item)){search.value='';populate();canFollow=true}
        choose(item)
        finish()
      }
      panel.append(card)
    }
    album.append(panel)
    sheet.classList.add('unpacked');origin.setAttribute('aria-expanded','true')
    panel.onkeydown=e=>{
       const key=e.key,step={ArrowLeft:-1,ArrowRight:1,ArrowUp:-cols,ArrowDown:cols}[key]
       if(!step)return
       e.preventDefault()
       cancelLeave()
       const i=[...panel.children].indexOf(e.target)
       panel.children[Math.max(0,Math.min(order.length-1,i+step))].focus({preventScroll:true})
    }
    if(keyboard)panel.children[anchorIndex].focus({preventScroll:true})
 }
 document.addEventListener('pointerdown',e=>{
   if(open&&!open.panel.contains(e.target))dismiss()
 },true)
 window.addEventListener('resize',()=>{
   if(open&&(innerWidth!==open.viewW||innerHeight!==open.viewH))dismiss()
 })
 document.addEventListener('visibilitychange',()=>{if(document.hidden)dismiss()})
 function mark(value,pending){
   for(const {bin:g,b} of shown){
     const v=g.items.find(o=>o===value&&filter(o))|| (filter(g.cover)?g.cover:g.items.find(filter))
     if(!v)continue
     showImage(b,v);b.dataset.item=v.id
     b.setAttribute('aria-pressed',String(v===value))
     b.classList.toggle('pending',g.items.includes(pending))
     if(canFollow&&v===value){
       sheet.scrollTop=Math.max(0,relative(b,'offsetTop')-sheet.offsetTop+b.offsetHeight/2-sheet.clientHeight*.46)
       canFollow=false
     }
   }
   canFollow=false
   for(const b of album.querySelectorAll('#openPrints [data-pick]')){
     b.setAttribute('aria-pressed',String(b.dataset.pick===value.id))
     b.classList.toggle('pending',b.dataset.pick===pending?.id)
   }
   info(value)
 }
 sheet.addEventListener('scroll',()=>{
   if(open&&open.scrollY!==sheet.scrollTop)dismiss()
   if(sheet.querySelector('.pointed')){sheet.querySelector('.pointed').classList.remove('pointed');info(active().outfit)}
 })
 return {close,dismiss,mark,populate,reel}
}
