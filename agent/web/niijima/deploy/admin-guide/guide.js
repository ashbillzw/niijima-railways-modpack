(()=>{
const root=document.getElementById('guide')
const lang = new URLSearchParams(location.search).get('lang') || 'zh'
const column = ['en','ja'].indexOf(lang)
const t = s => column < 0 ? s : guideText[s]?.[column] ?? s
if (column >= 0) {
 document.documentElement.lang = root.lang = lang
 const text = document.createTreeWalker(root, NodeFilter.SHOW_TEXT)
 while(text.nextNode()) text.currentNode.data=t(text.currentNode.data)
 document.title=t(document.title)
 for (const el of document.querySelectorAll('[aria-label]')) el.setAttribute('aria-label',t(el.getAttribute('aria-label')))
}
const groups=[
['入服与担保','M3 21h18M5 21V4l10-2v19M15 5h4v16M11 12h.1','主服新人由老玩家担保，累计游玩 30 分钟后可独立游玩。创造服担保一次即可，也认可主服的普通玩家和老玩家。',[
['主服放行 · 生存','/gamemode survival <玩家名>','受限新人成功切到生存后，系统会记录管理员放行，并尝试发放欢迎信。','old'],
['创造服放行 · 创造','/gamemode creative <玩家名>','在创造服对受限新人执行，可免去本服担保。请勿在主服用此指令放行。'],
['担保新人','/担保 <玩家名>','由老玩家执行。新人会传送到担保人身边。主服新人尚未独立时，担保人下线后需重新担保。'],
['补领教程书','/教程','请玩家本人输入。已有书或正在等待担保时，直接打开教程。'],
['老玩家资格','','首次加入已超过一个月，累计游玩超过一小时。创造服取两服中较高的身份。'],
['等待担保','','主服为旁观模式，创造服为冒险模式。切到生存或创造都会免去本服担保。']
]],
['玩家与背包','M16 21v-2a4 4 0 0 0-4-4H7a4 4 0 0 0-4 4v2M9.5 11a4 4 0 1 0 0-8 4 4 0 1 0 0 8M17 4q6 3 0 7M19 15q3 1 3 6','查看玩家物品时，留意拖动或取出物品会改变玩家的库存。',[
['查看背包','/view inv <玩家名>','','old'],
['查看末影箱','/view echest <玩家名>'],
['查看饰品栏','/view curios <玩家名>'],
['查看所在坐标','/data get entity <玩家名> Pos'],
['查看所在维度','/data get entity <玩家名> Dimension'],
['传送到玩家身边','/tp @s <玩家名>','移动自己，玩家留在原地。'],
['将玩家传送过来','/tp <玩家名> @s','确认落脚处安全后再执行。'],
['踢出游戏','/kick <玩家名> [原因]','','old'],
['永久封禁','/ban <玩家名> [原因]','','old'],
['查询封禁名单','/banlist players'],
['解除封禁','/pardon <玩家名>']
]],
['领地','M3 6l6-3 6 3 6-3v15l-6 3-6-3-6 3ZM9 3v15M15 6v15','额外额度是基础额度之外的数量。调整前先查询当前值，修改后再查一次。',[
['查询所在区块','/ftbchunks info'],
['绕过领地保护','/ftbchunks admin bypass_protection','只影响自己。处理完毕后再执行一次，确认已关闭。','old'],
['查询额外领地额度','/ftbchunks admin extra_claim_chunks <玩家名> get'],
['增加领地额度','/ftbchunks admin extra_claim_chunks <玩家名> add <数量>','在原有额外额度上增加。','old'],
['设置额外领地额度','/ftbchunks admin extra_claim_chunks <玩家名> set <数量>','覆盖原有额外额度。'],
['查询额外强加载额度','/ftbchunks admin extra_force_load_chunks <玩家名> get'],
['增加强加载额度','/ftbchunks admin extra_force_load_chunks <玩家名> add <数量>','额外常加载区块会增加服务器负担。'],
['设置额外强加载额度','/ftbchunks admin extra_force_load_chunks <玩家名> set <数量>']
]],
['邮件与经济','M4 5h16a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2ZM2 7l10 7 10-7','主服新人欢迎信已附 500 元现金。收到漏发反馈时，先请玩家检查收件箱和未领附件。',[
['打开自己的收件箱','/email inbox'],
['为玩家打开收件箱','/email inbox <玩家名>','需要 4 级权限，玩家须在线。收件箱会在对方屏幕上打开，请先告知对方。'],
['新人礼包','','教程书、铁锭 ×32、橡木原木 ×32、面包 ×32，以及 500 元现金。'],
['回归礼包','','电脑、空白音乐唱片、炼药锅各一件。回归信没有启动资金。'],
['查询账户余额','/numismatics view <玩家名>','查询、入账和扣款均需要 2 级权限，只涉及账户余额，不含随身现金。'],
['向账户入账','/numismatics pay <玩家名> <金额>','单位为元。仅在确认补款时使用，入账后复核余额。'],
['从账户扣款','/numismatics deduct <玩家名> <金额>','单位为元。核对对象、金额和原因后再扣款。'],
['硬币面额','','1 元、8 元、16 元、64 元、512 元、4,096 元。'],
]],
['列车与外卖','M5 17V6Q5 3 12 3T19 6V17Q19 19 17 19H7Q5 19 5 17ZM5 12h14M12 5v7M9 15h.1M15 15h.1M8 19l-2 3M16 19l2 3','列车调试和重置外卖额度需要 2 级权限。列车可填 UUID 或完整车名，含空格或中文的名称用英文双引号括起，重名时用 UUID。',[
['列出列车','/trainresync debug list [关键词]','查看列车 UUID 和目的地。'],
['查询列车状态','/trainresync debug info <列车>','查看位置、速度、脱轨状态、司机和时刻表。'],
['排查信号阻塞','/trainresync debug signals <列车>'],
['查看分岔路径','/trainresync debug path <列车>'],
['检查列车引用','/trainresync debug check [列车]','留空时检查全部列车，不会修复。'],
['查附近轨道节点','/trainresync debug at <维度> <x> <y> <z>','在已加载区块检查指定位置。'],
['查看跟踪状态','/trainresync debug trace'],
['跟踪列车一分钟','/trainresync debug trace <列车> 60 file','全服共用一个跟踪目标。新跟踪会替换上一个，详情写入日志。'],
['停止跟踪','/trainresync debug stop','会停止全服当前的跟踪。'],
['查看配送中的订单','/美团 查看订单','请配送员本人输入。'],
['重置动物单额度','/niijima-debug meituan resetCooldown <玩家名>','目标须在线。保留正在配送的订单。']
]],
['管理工具','M14 6a5 5 0 0 0-6 6l-5 5a3 3 0 0 0 4 4l5-5a5 5 0 0 0 6-6l-3 3-3-3 3-3Z','自由相机随 1.6.a 提供，默认关闭。游戏内管理权限由服务器授予。',[
['切换自由相机','鼠标 5','鼠标前侧键。再次按下退出自由相机。'],
['查看在线玩家','/list'],
['私聊玩家','/tell <玩家名> <消息>'],
['显示区块边界','F3 + G','再次按下隐藏。'],
['显示实体碰撞箱','F3 + B','再次按下隐藏。'],
['复制当前位置','F3 + C','短按复制当前位置和朝向的传送指令，切勿长按。'],
['切换旁观模式','/gamemode spectator @s','只切换自己。'],
['退出旁观 · 主服','/gamemode survival @s'],
['退出旁观 · 创造服','/gamemode creative @s']
]]
]
const labels={old:'原有',new:'新增'}
const nav=root.querySelector('nav'),panes=root.querySelector('.panes'),input=root.querySelector('input')
const icon=path=>'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="'+path+'"/></svg>'
const glyph='M9 9h11v12H9zM15 6V3H4v12h2'
function make(parent,tag,cls,txt){
 const item=document.createElement(tag)
 item.className=cls
 if(txt)item.textContent=txt
 parent.appendChild(item)
 return item
}
const commands=[]
function fill(){
 const player=input.validity.valid?input.value:''
 for(const [out,pattern] of commands){
  out.replaceChildren()
  const start=pattern.indexOf(' [')
  const template=start===-1?pattern:pattern.slice(0,start)
  for(const bit of template.split(/(<[^>]+>)/g)){
   if(bit.startsWith('<'))make(out,'span','param',bit==='<玩家名>'&&player?player:'<'+t(bit.slice(1,-1))+'>')
   else out.append(bit)
  }
  if(start!==-1)make(out,'span','optional',' ['+t(pattern.slice(start+2,-1))+']')
 }
}
function openPane(active){
 Array.from(nav.children).forEach((button,n)=>{
  button.setAttribute('aria-pressed',String(active===n))
  panes.children[n].hidden=active!==n
 })

}
async function copy(out,button,msg){
 if(out.dataset.player&&!input.reportValidity())return
 const suffix=out.querySelector('.optional')
 const text=suffix?out.textContent.slice(0,-suffix.textContent.length):out.textContent
 clearTimeout(button.timer)
 msg.textContent=''
 let ok=false
 try{await navigator.clipboard.writeText(text);ok=true}catch{}
 if(!ok){
  const sel=window.getSelection(),range=document.createRange()
  range.selectNodeContents(out)
  if(suffix)range.setEndBefore(suffix)
  sel.removeAllRanges()
  sel.addRange(range)
  try{ok=document.execCommand('copy')}catch{}
  if(ok)sel.removeAllRanges()
 }
 if(ok){
  button.classList.add('done')
  button.innerHTML=icon('M4 12l5 5 11-11')+t('已复制')
 }else msg.textContent=t('已选中，请手动复制')
 button.timer=setTimeout(()=>{button.innerHTML=icon(glyph)+t('复制');button.classList.remove('done');msg.textContent=''},2400)
}
groups.forEach(([titleText,path,lead,rows],i)=>{
 const name=t(titleText)
 const btn=make(nav,'button','')
 btn.type='button'
 btn.innerHTML=icon(path)
 btn.append(name)
 const pane=make(panes,'section','')
 pane.id='guide-section-'+i
 pane.setAttribute('aria-label',name)
 btn.setAttribute('aria-controls',pane.id)
 btn.addEventListener('click',()=>openPane(i))
 const head=make(pane,'div','head')
 make(head,'h2','',name)
 make(head,'p','intro',t(lead))
 for(const [label,pattern,description,kind='new'] of rows){
  const action=t(label),note=t(description)
  const row=make(pane,'article',kind)
  const title=make(row,'div','action')
  make(title,'i','dot')
  make(title,'span','sr',t(labels[kind]))
  title.append(action)
  if(!pattern){make(row,'div','ref',note);continue}
  if(pattern.startsWith('/')){
   const out=make(row,'code','text')
   if(pattern.includes('<玩家名>'))out.dataset.player='1'
   commands.push([out,pattern])
   const b=make(row,'button','copy')
   b.type='button'
   b.innerHTML=icon(glyph)+t('复制')
   b.setAttribute('aria-label',t('复制')+' '+action)
   if(note)make(row,'div','note',note)
   const msg=make(row,'div','feedback')
   msg.setAttribute('aria-live','polite')
   b.addEventListener('click',()=>copy(out,b,msg))
  }else{
   make(row,'kbd','',t(pattern))
   if(note)make(row,'div','note',note)
  }
 }
})
const names=root.querySelector('#names')
const servers=root.querySelectorAll('.servers button')
let server='create-cn', roster=null, message='', selected=-1, request=null, lastRead=0
function closeList(){
 names.hidden=true
 input.setAttribute('aria-expanded','false')
 input.removeAttribute('aria-activedescendant')
 selected=-1
}
function choose(name){
 input.value=name
 fill()
 closeList()
}
function showNames(){
 names.replaceChildren()
 selected=-1
 input.removeAttribute('aria-activedescendant')
 names.hidden=false
 input.setAttribute('aria-expanded','true')
 const search=input.value.toLowerCase()
 if(roster){
  const recent=Date.now()-lastRead<45000
  const groups=recent&&roster.online!==null
    ? [['在线',roster.online],['离线',roster.history]]
    : [['历史玩家',[...(roster.online||[]),...roster.history]]]
  let n=0
  for(const [label,players] of groups){
   const matches=players.filter(s=>s.toLowerCase().includes(search))
   if(!matches.length)continue
   const group=make(names,'div','')
   group.setAttribute('role','group')
   group.setAttribute('aria-label',t(label))
   make(group,'strong',label==='在线'?'online':'',t(label))
   for(const name of matches){
    const option=make(group,'div','',name)
    option.id='player-'+n++
    option.setAttribute('role','option')
    option.addEventListener('click',()=>choose(name))
   }
  }
 }
 if(!names.childElementCount)make(names,'div','message',t(message||'无匹配玩家'))
 names.scrollTop=0
}
async function refresh(){
 request?.abort()
 const ctrl=request=new AbortController()
 const timeout=setTimeout(()=>ctrl.abort(),6000)
 message='正在读取名单…'
 if(!names.hidden&&!roster)showNames()
 try{
  const response=await fetch(server+'.json',{cache:'no-store',signal:ctrl.signal,credentials:'omit'})
  if(!response.ok)throw Error()
  const data=await response.json()
  if(request!==ctrl)return
  for(const list of [data.history,data.online===null?[]:data.online]){
   if(!Array.isArray(list)||!list.every(s=>typeof s==='string'&&/^[a-zA-Z0-9_]{1,16}$/.test(s)))throw Error()
  }
  const stamp=Date.parse(response.headers.get('Date'))||Date.now()
  lastRead=Date.now()-Math.abs(stamp-data.updated*1000)
  if(!Number.isFinite(lastRead))lastRead=0
  roster=data
  message=''
 }catch{
  if(request!==ctrl)return
  roster=null
  message='名单暂不可用，可手动输入'
 }finally{
  clearTimeout(timeout)
  if(request===ctrl){
   request=null
   if(!names.hidden)showNames()
  }
 }
}
function openList(){
 if(!request&&Date.now()-lastRead>15000)refresh()
 showNames()
}
for(const button of servers)button.addEventListener('click',()=>{
 if(server===button.dataset.id)return
 server=button.dataset.id
 servers.forEach(b=>b.setAttribute('aria-pressed',String(b===button)))
 closeList()
 input.value=''
 fill()
 roster=null
 lastRead=0
 refresh()
})
input.addEventListener('focus',openList)
input.addEventListener('click',()=>{if(names.hidden)openList()})
input.addEventListener('input',()=>{fill();showNames()})
input.addEventListener('blur',closeList)
names.addEventListener('mousedown',e=>e.preventDefault())
input.addEventListener('keydown',e=>{
 if(e.isComposing)return
 if(e.key==='Escape'&&!names.hidden){e.preventDefault();closeList();return}
 if(e.key!=='ArrowDown'&&e.key!=='ArrowUp'&&e.key!=='Enter')return
 if(names.hidden&&e.key==='Enter')return
 e.preventDefault()
 if(names.hidden)openList()
 const options=names.querySelectorAll('[role=option]')
 if(e.key==='Enter'){
  if(options[selected])choose(options[selected].textContent)
  else closeList()
  return
 }
 if(!options.length)return
 options[selected]?.removeAttribute('aria-selected')
 selected=e.key==='ArrowDown'?(selected+1)%options.length:(selected<=0?options.length:selected)-1
 const current=options[selected]
 current.setAttribute('aria-selected','true')
 current.scrollIntoView({block:'nearest'})
 input.setAttribute('aria-activedescendant',current.id)
})
setInterval(()=>{if(!document.hidden&&!names.hidden&&!request&&selected<0)refresh()},20000)
refresh()
fill()
openPane(0)
})()
