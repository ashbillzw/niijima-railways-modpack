// Midpoint of the eyes in source sprite pixels. The sprites are trimmed to
// the full pose (including outstretched hands), not to the face.
const eyes=[
  null,[63,66],[55,65],[115,78],[74,66],[111,70],[92,78],[81,64],
  [124,68],[63,72],[74,65],[111,79],[85,70],[106,86],[98,75],
  [79,66],[73,82],[94,63],[93,82],[85,74],[83,75],[160,70],
  [106,78],[168,62],[64,85],[143,65],[57,64],[94,65],[118,91],
  [97,71],[82,79],[90,80],[68,80],[89,68],[65,95],[101,80],
  [82,67],[141,87],[80,83],[97,63],[150,75],[115,74],[63,68],
  [98,65],[58,66],[155,64],[126,68],[111,66],[119,61],[74,73],
  [94,72],[119,64],[145,72]
];
const guests={201:[65,65],202:[70,73],204:[75,67],205:[93,81]};
export function eyePosition(id){
  const n=Number(id.slice(0,3));
  return eyes[n]||guests[n];
}
export const groups={
  cast:['765AS','Princess','Fairy','Angel','EX'],
  dress:['SSR','SR','周年','舞台','主题','生日','纪念','私服','Guest']
};
// cards.json category 33 only. EX047 is the series anniversary (36).
// Rank variants have a different hundreds digit.
const anniversaries=new Set([7,12,16,30,39,52,62,63,79,89]);
export function category(item){
  if(!item.outfits){
    if(item.sourceId)return item.kind;
    const prefix=item.code?.slice(0,2).toUpperCase();
    if(prefix==='EX')return anniversaries.has(Number(item.code.slice(2))%100)?'周年':'主题';
    if(prefix==='GS')return 'Guest';
    return item.kind==='日常'?'私服':item.kind;
  }
  const n=Number(item.id.slice(0,3));
  if(n>=1&&n<=13)return '765AS';
  return ({1:'Princess',2:'Fairy',3:'Angel'})[item.type]||'EX';
}

// 765AS is its own shelf. The other three shelves contain the 39 Project members.
const terms={
  '765AS':['765PRO ALLSTARS','765プロオールスターズ','ナムコプロオールスターズ','AS'],
  Princess:['プリンセス','プリンセススターズ','Princess Stars','Pr'],
  Fairy:['フェアリー','フェアリースターズ','Fairy Stars','Fa'],
  Angel:['エンジェル','エンジェルスターズ','Angel Stars','An'],
  EX:['エクストラ','Extra'],
  周年:['アニバーサリー','anniversary','anniv'],主题:['テーマ','theme','主題','シリーズ'],
  舞台:['stage','ステージ'],生日:['birthday','誕生日'],纪念:['記念','memorial','印花'],Guest:['GS','ゲスト','嘉宾'],
  SSR:['エスエスレア','エスエスアール'],SR:['エスレア','エスアール'],
  私服:['日常','普段着','日常服','casual','daily'],其他:['その他','other']
};
const normalize=s=>s.normalize('NFKC').toLowerCase().replace(/[ぁ-ゖ]/g,c=>String.fromCharCode(c.charCodeAt(0)+96)).replace(/\s+/g,'');
const exact=new Map();
for(const [group,words] of Object.entries(terms)){
  for(const word of [group,...words])exact.set(normalize(word),group);
}
export const isPrivateTerm=word=>exact.get(normalize(word))==='私服';
export function albumSearch(query,aliases={}){
  const q=normalize(query);
  const tokens=query.trim().split(/\s+/).map(normalize);
  return item=>{
    if(!q)return true;
    const group=category(item);
    const fields=[item.privateName,item.sourceId,item.label,item.id,item.name,item.code,item.title,item.ruby,item.en,aliases[item.id],group,...(terms[group]||[])];
    if(item.variant)fields.push('another'+item.variant,'アナザー'+item.variant);
    const words=fields.filter(Boolean).map(normalize);
    const match=t=>{
      if(!item.outfits&&['ex','pr'].includes(t))return item.code?.slice(0,2).toLowerCase()===t;
      if(exact.has(t))return exact.get(t)===group||(exact.get(t)==='私服'&&item.privateType!=null);
      return words.some(w=>w.includes(t));
    };
    return match(q)||tokens.every(match);
  };
}
