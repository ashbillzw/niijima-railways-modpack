(()=>{
const root=document.getElementById('guide')
const lang = new URLSearchParams(location.search).get('lang') || 'zh'
const column = ['en','ja'].indexOf(lang)
const t = (s,prefix='') => column < 0 ? s : guideText[prefix+s]?.[column] ?? s
if (column >= 0) {
 document.documentElement.lang = root.lang = lang
 const text = document.createTreeWalker(root, NodeFilter.SHOW_TEXT)
 while(text.nextNode()) text.currentNode.data=t(text.currentNode.data)
 document.title=t(document.title)
 for (const el of document.querySelectorAll('[aria-label]')) el.setAttribute('aria-label',t(el.getAttribute('aria-label')))
}
const groups=[
["入服与担保","主服累计游玩满 30 分钟后免担保。创造服只需担保一次。主服普通玩家和老玩家在创造服免担保。",[
["主服放行 · 生存","/gamemode survival <玩家名>","切换成功后记录放行，触发欢迎信发放。"],
["创造服放行 · 创造","/gamemode creative <玩家名>","免除创造服担保。请勿在主服执行。"],
["担保新人","/担保 <玩家名>","老玩家执行。新人传送至担保人身边。主服新人未满 30 分钟时，担保人下线需重新担保。"],
["补领教程书","/教程","玩家本人执行。已有书或等待担保时直接打开教程。"]
]],
["玩家与背包","拖动或取出物品会直接修改玩家库存。",[
["查看背包","/view inv <玩家名>"],
["查看末影箱","/view echest <玩家名>"],
["查看饰品栏","/view curios <玩家名>"],
["查询坐标","/data get entity <玩家名> Pos","","query"],
["查询维度","/data get entity <玩家名> Dimension","","query"],
["踢出玩家","/kick <玩家名> [原因]"],
["永久封禁","/ban <玩家名> [原因]","","risk"],
["查询封禁名单","/banlist players","","query"],
["解除封禁","/pardon <玩家名>"]
]],
["领地","额外额度以区块为单位。get 查询，add 追加，set 覆盖。",[
["查询当前区块","/ftbchunks info","","query"],
["绕过领地保护","/ftbchunks admin bypass_protection","仅对自身生效。操作后再次执行以关闭。"],
["查询额外领地额度","/ftbchunks admin extra_claim_chunks <玩家名> get","","query"],
["增加领地额度","/ftbchunks admin extra_claim_chunks <玩家名> add <数量>"],
["设置额外领地额度","/ftbchunks admin extra_claim_chunks <玩家名> set <数量>"],
["查询额外强加载额度","/ftbchunks admin extra_force_load_chunks <玩家名> get","","query"],
["增加强加载额度","/ftbchunks admin extra_force_load_chunks <玩家名> add <数量>","强加载区块会增加服务器负载。","risk"],
["设置额外强加载额度","/ftbchunks admin extra_force_load_chunks <玩家名> set <数量>","","risk"]
]],
["邮件与经济","",[
["打开自己的收件箱","/email inbox"],
["为玩家打开收件箱","/email inbox <玩家名>"],
["新人礼包","","教程书、铁锭 ×32、橡木原木 ×32、面包 ×32、现金 500 元。","query"],
["回归礼包","","电脑 ×1、空白音乐唱片 ×1、炼药锅 ×1。","query"],
["查询余额","/numismatics view <玩家名>","","query"],
["账户入账","/numismatics pay <玩家名> <金额>"],
["账户扣款","/numismatics deduct <玩家名> <金额>"]
]],
["列车","列车调试需 2 级权限。<列车> 接受 UUID 或完整车名。中文或含空格的车名用英文双引号括起，重名用 UUID。",[
["列出列车","/trainresync debug list [关键词]","返回列车 UUID 和目的地。","query"],
["查询列车状态","/trainresync debug info <列车>","返回位置、速度、脱轨状态、司机和时刻表。","query"],
["排查信号阻塞","/trainresync debug signals <列车>","","query"],
["查看分岔路径","/trainresync debug path <列车>","","query"],
["检查列车引用","/trainresync debug check [列车]","省略参数时检查全部列车。","query"],
["查询轨道节点","/trainresync debug at <维度> <x> <y> <z>","仅查询已加载区块。","query"],
["查看跟踪状态","/trainresync debug trace","","query"],
["跟踪列车 60 秒","/trainresync debug trace <列车> 60 file","结果写入日志。全服仅跟踪一列，新目标会替换现有目标。"],
["停止全服跟踪","/trainresync debug stop","","risk"]
]],
["管理工具","",[
["切换自由相机","鼠标 5","鼠标前侧键。再次按下退出。"],
["列出在线玩家","/list","","query"],
["私聊玩家","/tell <玩家名> <消息>"],
["切换区块边界","F3 + G"],
["切换实体碰撞箱","F3 + B"],
["复制传送指令","F3 + C","短按复制当前位置和朝向。长按会使游戏崩溃。"]
]]
]
const labels={query:'查询',operation:'操作',risk:'高风险'}
const nav=root.querySelector('nav'),panes=root.querySelector('.panes'),input=root.querySelector('input')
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
  button.textContent=t('已复制')
 }else msg.textContent=t('已选中，请手动复制')
 button.timer=setTimeout(()=>{button.textContent=t('复制');button.classList.remove('done');msg.textContent=''},2400)
}
groups.forEach(([titleText,lead,rows],i)=>{
 const name=t(titleText,'nav.')
 const btn=make(nav,'button','',name)
 btn.type='button'
 const pane=make(panes,'section','')
 pane.id='guide-section-'+i
 pane.setAttribute('aria-label',name)
 btn.setAttribute('aria-controls',pane.id)
 btn.addEventListener('click',()=>openPane(i))
 const head=make(pane,'div','head')
 make(head,'h2','',name)
 if(lead)make(head,'p','intro',t(lead))
 for(const [label,pattern,description='',kind='operation'] of rows){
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
   b.textContent=t('复制')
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
