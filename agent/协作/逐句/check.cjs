const assert=require("node:assert/strict"),fs=require("fs"),path=require("path"),os=require("os");
let chromium;
try { ({chromium}=require('playwright')) }
catch { ({chromium}=require(process.env.USERPROFILE+'/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright')) }
const {spawn,execFileSync}=require("node:child_process");
const env={...process.env,ZHUJU_HOME:fs.mkdtempSync(path.join(os.tmpdir(),'zhuju-')),ZHUJU_PORT:process.env.ZHUJU_TEST_PORT||'18772'};
env.ZHUJU_SNAPSHOT=path.join(env.ZHUJU_HOME,'review.json');
const py=(...args)=> JSON.parse(execFileSync("python",["-B","agent.py",...args],{encoding:"utf8",env,windowsHide:true}));
const read=()=>py("read","c17");
(async()=>{
const srv=spawn("python",["-B","server.py"],{env,windowsHide:true,stdio:['ignore','pipe','inherit']});
let b;
try{
 await new Promise((res,rej)=>{srv.stdout.once('data',res);srv.once('exit',()=>rej(Error('server failed')))});
 execFileSync("python",["-B","-c",`
import errno,server
for cls in (server.LocalServer, server.ThreadingHTTPServer):
    try:
        duplicate=cls(("127.0.0.1",server.port),server.Handler)
    except OSError as e:
        assert e.errno in (errno.EACCES,errno.EADDRINUSE,10013,10048), e
    else:
        duplicate.server_close()
        raise AssertionError("duplicate editor on one port")
`],{env,windowsHide:true});
 b=await chromium.launch({executablePath:process.env.CHROME_PATH||'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true});
 const p=await b.newPage({viewport:{width:1100,height:850}});p.setDefaultTimeout(3800);
 let errors=[];p.on("pageerror",e=>errors.push(String(e)));
 await p.goto(`http://127.0.0.1:${env.ZHUJU_PORT}/?doc=c17`);
 await p.waitForFunction(()=>document.querySelector('#title').value);
 await p.screenshot({path:path.join(env.ZHUJU_HOME,'desktop.png')});
 await p.setViewportSize({width:390,height:794});await p.screenshot({path:path.join(env.ZHUJU_HOME,'phone.png')});
 assert(await p.evaluate(()=>document.body.scrollWidth<=innerWidth));
 await p.setViewportSize({width:840,height:760});
 const t=i=>p.locator('.row textarea').nth(i),v=()=>p.inputValue('#body');
 const first=await t(0).inputValue();
 if(process.env.ZHUJU_PREVIEW)await p.screenshot({path:process.env.ZHUJU_PREVIEW,fullPage:true});
 await p.keyboard.press('r');await p.waitForFunction(a=>document.querySelector('.row textarea').value!==a,first);
 assert.equal(await v(),'');
 await p.click('#undo');await p.waitForFunction(a=>document.querySelector('.row textarea').value===a,first);
 await t(1).fill('诶，试一下');await p.keyboard.press('2');assert.equal(await v(),'');
 await t(1).dispatchEvent("compositionstart");assert(await p.evaluate(()=>composing));await t(1).dispatchEvent("keydown",{key:'Enter',bubbles:true,isComposing:false});assert.equal(await v(),'');await t(1).dispatchEvent("compositionend");assert(await p.evaluate(()=>!composing));
 await p.locator('.key').nth(1).click();
 await p.waitForFunction(()=>document.querySelector('#body').value==='诶，试一下2');
 await p.waitForSelector('.dots i');
 const status=p.locator('#status');
 assert.equal(await status.textContent(),'等下一组…');
 await p.evaluate(()=>{window.firstDot=document.querySelector('.dots i').getAnimations()[0]});
 await p.waitForFunction(()=>firstDot.currentTime>450);
 assert(await p.evaluate(()=>firstDot===document.querySelector('.dots i').getAnimations()[0]));
 if(process.env.ZHUJU_PREVIEW)await p.locator('.foot').screenshot({path:process.env.ZHUJU_PREVIEW.replace('.png','-dots.png')});
 await p.emulateMedia({reducedMotion:'reduce'});
 assert.equal(await p.locator('.dots i').first().evaluate(el=>el.getAnimations().length),0);
 await p.emulateMedia({reducedMotion:'no-preference'});
 let s=read();assert(s.waiting);assert.equal(s.recent.at(-1).pick,2);
 const choices=["中文一。","中文二！","中文三？","中文四。"];
 py('offer','c17',s.request,...choices);await p.waitForFunction(x=>document.querySelector('.row textarea').value===x,choices[0]);
 assert.equal(await status.textContent(),'');
 await p.keyboard.press('3');await p.waitForFunction(()=>document.querySelector('#body').value.endsWith("三？"));
 const stale=read().request;
 await p.click('#undo');await p.waitForFunction(()=>document.querySelector('#body').value.endsWith('2'));
 assert.throws(()=>py('offer','c17',stale,...choices));
 await p.click('#redo');await p.waitForFunction(()=>document.querySelector('#body').value.endsWith("三？"));
 await p.click('#break');await p.waitForFunction(()=>document.querySelector('#body').value.endsWith("\n\n"));
 await t(3).fill("两行\n收尾");await t(3).press('Enter');await p.waitForFunction(()=>document.querySelector('#body').value.endsWith('收尾'));
 await p.reload();await p.waitForFunction(()=>document.querySelector('#body').value.endsWith('收尾'));
 assert.equal(await v(),"诶，试一下2中文三？\n\n两行\n收尾");
 assert(fs.existsSync(path.join(env.ZHUJU_HOME,'c17','previous.json')));
 const file=p.waitForEvent('download');await p.click('#export');assert.equal(fs.readFileSync(await (await file).path(),'utf8'),await v());
 await p.click('#new');await p.waitForURL(u=>u.search!=='?doc=c17');await p.waitForFunction(()=>document.activeElement.id==='title');
 await p.fill('#title','第二份稿件');await p.click('#docs');await p.locator('#menu button').filter({hasText:'C17'}).click();await p.waitForFunction(()=>document.querySelector('#body').value.endsWith('收尾'));
 assert.deepEqual(read().body,JSON.parse(fs.readFileSync(env.ZHUJU_SNAPSHOT,'utf8')).body);
 const restored=execFileSync('python',['-B','-X','utf8','-c','import writer,json;print(json.dumps(writer.init()))'],{env:{...env,ZHUJU_HOME:path.join(env.ZHUJU_HOME,'restored')},encoding:'utf8',windowsHide:true});
 assert.deepEqual(JSON.parse(restored),JSON.parse(fs.readFileSync(env.ZHUJU_SNAPSHOT,'utf8')));
 py('offer','c17',read().request,...choices);
 await p.waitForFunction(x=>options[0].value===x,choices[0]);
 const template='（原文）请点击$[哪里]按钮，领取礼包！$5 $$[示例]';
 await p.fill('#body',template);
 await p.waitForFunction(()=>s.slot&&s.waiting&&options.every(x=>!x.value));
 assert.deepEqual(read().instructions,['哪里']);
 py('offer','c17',read().request,'左边的','右边的','下面的','上面的');
 await p.waitForFunction(()=>options[2].value==='下面的');
 await p.click('#reroll');await p.waitForFunction(()=>s.waiting);
 assert.equal(await v(),template);
 py('offer','c17',read().request,'甲','乙','丙','丁');
 await p.waitForFunction(()=>options[2].value==='丙');
 await t(2).fill('邮件下方的');await t(2).press('Enter');
 await p.waitForFunction(x=>!s.slot&&options[0].value===x,choices[0]);
 assert.equal(await v(),template.replace('$[哪里]','邮件下方的'));
 await p.click('#undo');await p.waitForFunction(()=>s.slot&&options[2].value==='邮件下方的');
 assert.equal(await v(),template);
 await p.click('#redo');await p.waitForFunction(()=>!s.slot);
 assert.deepEqual(read().options,choices);
 const base=read();
 await t(2).fill('直接在群里问。');
 const rw=p.locator('.reword').nth(2);
 await rw.click();
 await p.waitForFunction(()=>s.waiting&&s.reword==='直接在群里问。');
 const heading=p.locator('#count');
 assert.equal(await heading.textContent(),'直接在群里问。');
 assert.equal(await v(),base.body);assert.equal(read().n,base.n);
 py('offer','c17',read().request,'群里问就行。','群里喊一声。','来群里问问。','群里见。');
 await p.waitForFunction(()=>options[0].value==='群里问就行。');
 await p.click('#undo');
 await p.waitForFunction(()=>!s.reword&&options[2].value==='直接在群里问。');
 await p.click('#redo');
 await p.waitForFunction(()=>options[0].value==='群里问就行。');
 await p.locator('.choose').first().click();
 await p.waitForFunction(()=>!s.reword&&s.waiting);
 assert.equal(await v(),base.body+'群里问就行。');
 const last=read();
 const paused=py('pause','c17',String(last.rev));
 assert.equal(paused.body,last.body);assert(!paused.waiting);
 await p.waitForFunction(()=>!s.waiting&&!document.querySelector('.dots'));
 assert.throws(()=>py('offer','c17',last.request,...choices));
 await p.click('#reroll');
 await p.waitForSelector('.dots');
 assert.equal(await v(),last.body);
 py('offer','c17',read().request,...choices);
 await p.waitForFunction(x=>options[0].value===x,choices[0]);
 const part='保存🌏\n世界',prefix='🚃'+part+'。\n',draft=prefix+part+'！';
 const select=(start,end)=>p.locator('#body').evaluate((el,[a,b])=>{
   el.focus();el.setSelectionRange(a,b);
 },[start,end]);
 const button=p.locator('#reword-selection');
 await p.fill('#body',draft);
 assert(await button.isDisabled());
 await select(prefix.length-1,prefix.length);
 assert(await button.isDisabled());
 await select(prefix.length,prefix.length+part.length);
 await button.click();
 await p.waitForFunction(x=>s.waiting&&s.reword===x&&s.slot===x,part);
 assert.equal(await v(),draft);
 assert.deepEqual(read().selection,[[...prefix].length,[...prefix+part].length]);
 await p.reload();
 await p.waitForFunction(x=>document.querySelector('#count').textContent===x,part);
 py('offer','c17',read().request,'甲','乙','丙','丁');
 await p.waitForFunction(()=>options[1].value==='乙');
 const saved=JSON.parse(fs.readFileSync(env.ZHUJU_SNAPSHOT,'utf8'));
 await t(1).fill('另存一份');await t(1).press('Enter');
 const result=prefix+'另存一份！';
 await p.waitForFunction(x=>!s.slot&&body.value===x,result);
 assert.deepEqual(read().options,choices);
 await p.click('#undo');await p.waitForFunction(x=>body.value===x&&!!s.selection,draft);
 assert.equal(await t(1).inputValue(),'另存一份');
 await p.click('#redo');await p.waitForFunction(x=>body.value===x&&!s.selection,result);
 await select(0,2);await button.click();await p.waitForFunction(()=>s.slot==='🚃');
 const pendingId=read().request;
 await p.fill('#body','手改'+result);
 await p.waitForFunction(()=>!s.slot&&s.body.startsWith('手改'));
 assert.throws(()=>py('offer','c17',pendingId,...choices));
 assert.equal(await v(),'手改'+result);
 assert.deepEqual(read().options,choices);
 // A pre-selection writer used to restore the parked choices on candidate input.
 for(const id of ['paste','changed']){
   const dir=path.join(env.ZHUJU_HOME,id);fs.mkdirSync(dir);
   const prev={...saved,id};
   const cur={...prev,...prev.resume,rev:prev.rev+1,slot:null};delete cur.resume;
   if(id==='changed')cur.body='新正文'+cur.body;
   fs.writeFileSync(path.join(dir,'previous.json'),JSON.stringify(prev));
   fs.writeFileSync(path.join(dir,'current.json'),JSON.stringify(cur));
 }
 assert(!py('read','changed').selection);
 await p.goto('http://127.0.0.1:'+env.ZHUJU_PORT+'/?doc=paste');
 await p.waitForFunction(()=>s&&s.selection&&options[1].value==='乙');
 const pasted='改写\n第二行';
 await t(1).evaluate((el,text)=>{
   el.setRangeText(text,0,el.value.length,'end');
   el.dispatchEvent(new InputEvent('input',{bubbles:true,inputType:'insertFromPaste',data:text}));
 },pasted);
 await p.waitForFunction(x=>s.options[1]===x,pasted);
 await p.reload();await p.waitForFunction(x=>s&&s.slot===x,part);
 assert.deepEqual(await p.evaluate(()=>options.map(t=>t.value)),['甲',pasted,'丙','丁']);
 assert.equal(await v(),draft);
 await t(1).press('Enter');await p.waitForFunction(x=>body.value===x,prefix+pasted+'！');
 await p.click('#undo');await p.waitForFunction(x=>body.value===x&&!!s.selection,draft);
 assert.equal(await t(1).inputValue(),pasted);
 await p.locator('.reword').nth(1).click();
 await p.waitForFunction(x=>s.waiting&&s.reword===x,pasted);
 assert.equal(await heading.textContent(),pasted);
 assert.equal(await heading.getAttribute('title'),pasted);
 assert.equal(await v(),draft);
 assert.equal(py('read','paste').slot,part);
 py('offer','paste',py('read','paste').request,...choices);
 await p.waitForFunction(x=>options[0].value===x,choices[0]);
 assert.equal(await heading.textContent(),pasted);
 await p.click('#undo');await p.waitForFunction(x=>s.reword===x,part);
 assert.equal(await heading.textContent(),part);
 await p.click('#redo');await p.waitForFunction(x=>s.reword===x,pasted);
 assert.equal(await heading.textContent(),pasted);
 await t(0).press('Enter');await p.waitForFunction(x=>body.value===x,prefix+choices[0]+'！');
 assert.equal(await heading.getAttribute('title'),'');
 assert.deepEqual(errors,[]);console.log("PASS exclusive server, input + IME, reroll, undo, bridge, stale rejection, redo, break, refresh, export, multi-document, inline options, reword, animated wait, pause/resume, selected range + Unicode + stale draft, candidate paste and recovery");
}finally{if(b)await b.close();srv.kill()}
})().catch(e=>{console.error(e);process.exit(1)});
