import {chooseHome} from '../relay.mjs';
import assert from 'node:assert/strict';
const audio={wav:Buffer.from('abc')};
for(const reply of ['online','queued','warming','full','unauthorized','invalid','error','disabled','silent']){
 let probe=0,speech=0;
 const chosen=chooseHome(async()=>{probe++;return reply},async()=>{speech++;return audio});
 if(['silent','disabled'].includes(reply))assert.equal(await chosen,null);
 else if(reply==='online')assert.equal(await chosen,audio);
 else await assert.rejects(chosen);
 assert.equal(probe,reply==='silent'?2:1);
 assert.equal(speech,reply==='online'?1:0);
}
let replies=['silent','online'];
assert.equal(await chooseHome(async()=>replies.shift(),async()=>audio),audio);
await assert.rejects(chooseHome(async()=>'online',async()=>{throw Error('synthesis timeout')}));
await assert.rejects(chooseHome(async()=>{throw Error('certificate failure')},async()=>audio));
console.log('route guard OK');
