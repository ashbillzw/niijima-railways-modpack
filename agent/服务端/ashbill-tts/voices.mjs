import {existsSync} from 'node:fs';
import {dirname,resolve} from 'node:path';

// One entry per supported language. IDs are independent of presentation order.
export function catalog(cfg,file){
  const voices=[];
  const installed=(engine,paths)=>{
    if(cfg.role==='relay')return cfg.home[engine]===true;
    const spec=cfg[engine];
    if(!spec)return false;
    const base=dirname(file);
    for(const path of [spec.python,...paths.map(p=>resolve(base,spec.root,p))]){
      if(!path||!existsSync(resolve(base,path)))throw Error('Missing '+engine+' asset: '+path);
    }
    return true;
  };
  const haveQwen=installed('qwen',['model/config.json','model/model.safetensors','model/speech_tokenizer/config.json',
    'model/speech_tokenizer/model.safetensors','model/vocab.json','model/merges.txt']);
  const actors=['nailong','huolong','zhupai','kulou'];
  const haveIrodori=installed('irodori',['model/model.safetensors','model/tokenizer/tokenizer.json',
    'Irodori-TTS-4/irodori_tts/inference_runtime.py','codec/weights.pth',
    ...actors.flatMap(a=>[a+'/adapter_model.safetensors',a+'/adapter_config.json',a+'/reference.wav'])]);
  function add(group,name,model,languages){
    for(const language of languages){
      const id=group===cfg.voice&&language==='ja'?group:group+'-'+language;
      voices.push({id,language,model,group,name});
    }
  }
  const qwen=(id,name)=>haveQwen&&add('qwen-'+id,'千问-'+name,'qwen3-tts-1.7b-customvoice',['zh','en','ja','ko','ru']);
  const iro=(id,name)=>haveIrodori&&add('irodori-'+id,'Irodori-'+name,'irodori-tts',['ja']);
  qwen('serena','苏瑶');
  iro('nailong','奶龙');
  const zh=cfg.role==='relay'?cfg.home.mandarin===true:
    ['graph','auto'].includes(cfg.engine)&&cfg.zhRoot&&['config.json','vocab.txt','pytorch_model.bin']
      .every(p=>existsSync(resolve(dirname(file),cfg.zhRoot,'bert',p)));
  add(cfg.voice,'SoVITS-乌冬',cfg.model,zh?['ja','zh']:['ja']);
  iro('huolong','火龙');
  iro('zhupai','猪排');
  iro('kulou','骷髅');
  qwen('vivian','十三');
  qwen('ono-anna','小野杏');
  qwen('dylan','晓东');
  return voices;
}

export function family(voice){
  if(voice?.startsWith('qwen-'))return 'qwen';
  if(voice?.startsWith('irodori-'))return 'irodori';
  return 'sovits';
}

// A protected entry is a barrier: no job behind it may leapfrog it.
export function takeNext(queue,hot,now,limits){
  if(hot){
    for(let i=0;i<queue.length&&i<=limits.ahead;i++){
      const job=queue[i];
      if(family(job.voice)===hot){
        for(let j=0;j<i;j++)queue[j].skips++;
        return queue.splice(i,1)[0];
      }
      if(job.skips>=limits.skips||now-job.queued>=limits.waitMs)break;
    }
  }
  return queue.shift();
}
