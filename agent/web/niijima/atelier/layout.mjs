// The portrait plate needs a readable sidebar and two unobstructed view columns.
// Choose by usable space, not by device or orientation alone.
export function studioLayout(width,height){
  const ratio=width/Math.max(1,height);
  const side=width>=460 && ratio>=1.28;
  let format;
  if(side)format=width>=1100 && height>=640 && ratio>=1.48?'desktop':'compact';
  else format=width>=650 && height>=560?'book':'pocket';
  const split=width>=820 && height>=490 && ratio>=1;
  return {format,sheet:split?'split':'full',panorama:format==='desktop' && ratio>2.12};
}

export function mountLayout(){
  const {body,documentElement:root}=document;
  function measure(){
    const next=studioLayout(root.clientWidth,root.clientHeight);
    if(body.dataset.format!==next.format)body.dataset.format=next.format;
    if(body.dataset.sheet!==next.sheet)body.dataset.sheet=next.sheet;
    body.toggleAttribute('data-panorama',next.panorama);
  }
  measure();
  // Pick a layout before the renderer measures the stage on the same resize.
  window.addEventListener('resize',measure,{capture:true});
}

export function installReelTabs(sampler){
  const sections=[...sampler.querySelectorAll('.reel')];
  const tabs=document.createElement('div');
  tabs.className='reelTabs';
  tabs.setAttribute('role','tablist');
  const buttons=sections.map(section=>{
    const button=document.createElement('button');
    button.type='button';
    button.id=section.id+'Tab';
    button.textContent=section.querySelector('h2').textContent;
    button.setAttribute('role','tab');
    button.setAttribute('aria-controls',section.id);
    button.onclick=()=>select(button);
    tabs.append(button);
    return button;
  });
  function select(button){
    for(const [i,tab] of buttons.entries()){
      const selected=tab===button;
      tab.tabIndex=selected?0:-1;
      tab.setAttribute('aria-selected',String(selected));
      sections[i].classList.toggle('currentReel',selected);
    }
  }
  tabs.onkeydown=e=>{
    const next={ArrowRight:1,ArrowLeft:-1,Home:0,End:buttons.length-1};
    if(!Object.hasOwn(next,e.key))return;
    e.preventDefault();
    const index=buttons.indexOf(e.target);
    const pos=e.key.startsWith('Arrow')?(index+next[e.key]+buttons.length)%buttons.length:next[e.key];
    select(buttons[pos]);
    buttons[pos].focus();
  };
  sections[0].before(tabs);
  select(buttons[0]);
  function sync(){
    const single=document.body.dataset.format==='pocket';
    const active=sections.findIndex(section=>section.contains(document.activeElement));
    if(single&&active>=0)select(buttons[active]);
    for(const [i,section] of sections.entries()){
      if(single){
        section.setAttribute('role','tabpanel');
        section.setAttribute('aria-labelledby',buttons[i].id);
      }else{
        section.removeAttribute('role');
        section.removeAttribute('aria-labelledby');
      }
    }
  }
  sync();
  new MutationObserver(sync).observe(document.body,{attributes:true,attributeFilter:['data-format']});
  // Both reels are visible on a tablet. Keep the one that opened the album
  // selected if the window narrows before the album is dismissed.
  return section=>select(buttons[sections.indexOf(section)]);
}

// Reuse the same eight camera buttons and poses at every width. On a phone
// the four large previews become a row with a separate framing control.
export function installDirections(nav){
  const pairs=[...nav.querySelectorAll('.viewPair')];
  const frame=document.createElement('button');
  frame.type='button';
  frame.id='framing';
  const actions={body:document.getElementById('head'),head:document.getElementById('fit')};
  function sync(){
    const target=actions[nav.dataset.frame]||actions.body;
    frame.innerHTML=target.innerHTML;
    frame.setAttribute('aria-label',target.title);
  }
  let last=pairs[0];
  for(const pair of pairs){
    for(const button of pair.querySelectorAll('[data-view]')){
      button.dataset.caption=document.querySelector('.angles [data-view="'+button.dataset.view+'"]').title;
    }
    pair.addEventListener('click',()=>{last=pair;});
  }
  frame.onclick=()=>{
    const pair=nav.querySelector('.viewPair:has([aria-pressed=true])')||last;
    pair.querySelector(nav.dataset.frame==='head'?'[data-frame=body]':'[data-frame=head]').click();
  };
  nav.append(frame);
  sync();
  new MutationObserver(sync).observe(nav,{attributes:true,attributeFilter:['data-frame']});
}
