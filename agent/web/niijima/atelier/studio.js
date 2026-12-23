import {mountLayout} from './layout.mjs';
const $=id=>document.getElementById(id);
const salon=!!document.documentElement.dataset.assets||new URLSearchParams(location.search).get('salon')==='1';
document.body.classList.toggle('salon',salon);
if(salon)mountLayout();
const themes={3:'graphite',4:'quiet',5:'atelier',6:'pop'};
const first=selector=>document.querySelector(selector);
const edits=['a','b','c'];
const editLabels={
  shade:['阴影','阴影','阴影'],partsToggle:['部件','部件','部件显示'],
  exportToggle:['导出四面图','四面图','导出四面图'],normal:['通常','通常','通常发型'],
  shs:['SHS','SHS','SHS'],head:['头部','头部','头像特写'],fit:['全身','全身','全身']
};
const baseLabels={};
for(const id in editLabels)baseLabels[id]=($(id).querySelector('span')||$(id)).textContent;
const paths={
  shade:'<circle cx="12" cy="12" r="8.4"/><path d="M12 3.6a8.4 8.4 0 0 1 0 16.8Z" fill="currentColor" stroke="none"/>',
  exportToggle:'<path d="M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM17.5 14v8m-3.5-3.5 3.5 3.5 3.5-3.5"/>',
  fit:'<path d="M8 3H3v5m13-5h5v5m-18 8v5h5m8 0h5v-5M12 10v5m-3 3 3-3 3 3m-7-7 4 1 4-1"/><circle cx="12" cy="7.5" r="1.6"/>',
  collapse:'<path d="M3 4h18v16H3zM14 4v16M7 9l3 3-3 3"/>'
};
const defaults=Object.fromEntries(Object.keys(paths).map(id=>[id,$(id).querySelector('svg').innerHTML]));
const detail=document.createElement('div');
detail.className='garment';
const number=document.createElement('em'),title=document.createElement('span');
detail.append(number,title);
first('.identity').append(detail);
const outfit=first('#current small');
new MutationObserver(()=>{
  const [code,...name]=outfit.textContent.split(/\s+·\s+/);
  number.textContent=code;
  title.textContent=name.join(' · ');
}).observe(outfit,{childList:true});
function arrange(edit){
  const i=edits.indexOf(edit);
  if(i>=0)document.body.dataset.edit=edit;
  else delete document.body.dataset.edit;
  for(const id in editLabels)($(id).querySelector('span')||$(id)).textContent=i<0?baseLabels[id]:editLabels[id][i];
  for(const id in paths)$(id).querySelector('svg').innerHTML=i<0?defaults[id]:paths[id];
  $('query').placeholder=i<0?'搜索服装名称或编号':'搜索衣装或编号';
  first('.sectionTitle strong').textContent=i<0?'服装':'衣橱';
}
let viewer;
const gridIcon=first('#grid svg').innerHTML;
function workspace(){
  const atelier=document.body.dataset.theme==='atelier';
  const on=atelier&&$('stage').classList.contains('grid');
  // A keeps its controls and viewport in place on the drafting background.
  document.body.classList.toggle('work',on&&document.body.dataset.edit!=='a');
  first('#grid span').textContent=atelier?'工作区':'网格';
  $('grid').setAttribute('aria-label',atelier?'工作区':'网格');
  $('grid').title=on?'画册':'网格';
  first('#grid svg').innerHTML=atelier?'<path d="M3 8V3h5M16 3h5v5M3 16v5h5m13-5v5h-5M8 8h8v8H8zM12 8v8M8 12h8"/>':gridIcon;
  if(salon)return;
  const inDrawer=on||document.body.dataset.edit;
  if(inDrawer&&$('hairbar').parentElement!==$('library'))$('choose').after($('hairbar'));
  if(!inDrawer&&$('hairbar').parentElement===$('library'))first('.tips').before($('hairbar'));
}
document.addEventListener('viewer-ready',e=>{viewer=e.detail;});
new MutationObserver(workspace).observe($('stage'),{attributes:true,attributeFilter:['class']});
function select(){
  const theme=salon?'atelier':themes[location.hash[1]]||'quiet';
  const same=theme===document.body.dataset.theme;
  document.body.dataset.theme=theme;
  if(theme==='atelier'||document.body.dataset.edit)arrange(salon?'a':theme==='atelier'?location.hash[2]:'');
  if(!same&&innerWidth>800)document.body.classList.remove('fold');
  const grid=$('stage').classList.contains('grid');
  if(!same&&grid!==(theme==='graphite'||theme==='pop')){
    $('stage').classList.toggle('grid',!grid);
    $('grid').setAttribute('aria-pressed',String(!grid));
  }
  workspace();
  viewer?.draw();
  $('outfits').querySelector('[aria-pressed=true]')?.scrollIntoView({block:'nearest',inline:'nearest',container:'nearest'});
}
select();
addEventListener('hashchange',select);
$('stage').addEventListener('model-ready',e=>{
  const list=e.detail.group.children;
  $('meshes').textContent=list.length+' 网格';
  $('tris').textContent=list.reduce((n,m)=>n+m.geometry.index.count/3,0).toLocaleString()+' 三角面';
});
new MutationObserver(()=>{
  const name=$('roman').textContent;
  document.querySelector('.folio').textContent=name;
}).observe($('roman'),{childList:true});
$('outfits').addEventListener('wheel',e=>{
  if(document.body.dataset.theme!=='pop'||innerWidth<=800||e.shiftKey||e.ctrlKey||Math.abs(e.deltaY)<Math.abs(e.deltaX))return;
  $('outfits').scrollLeft+=e.deltaY;
  e.preventDefault();
},{passive:false});
