// A fallback used for an idol with a different wardrobe must not change intent.
export function wardrobeChoice(){
  let preferred='ss201';
  return {
    select(outfit){ preferred=outfit.code; },
    match(idol){ return idol.outfits.find(o=>o.code===preferred)||idol.outfits[0]; },
    get code(){return preferred;}
  };
}
