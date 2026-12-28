const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const read=s=>fs.readFileSync(s,'utf8');
const data=s=>JSON.parse(read(s+'.json'));
const evidence=data('evidence');
const D={switch:data('switch'),links:data('links')};
// Enumerate actual IDs independently from the binomial counter in four.py.
const T=data('Verified').tickets, entries=Object.keys(T).sort();
const byPattern=s=>entries.filter(id=>T[id].startsWith(s));
const django=s=>byPattern(s).filter(id=>id.startsWith('django__django-'));
const pivots=[], exclusions=[];
for(const a of django('1000'))for(const b of django('0100'))
 for(const c of django('0010'))for(const d of django('0001'))pivots.push([a,b,c,d]);
const onlyA=byPattern('1000').filter(id=>!id.startsWith('django__django-'));
for(const joint of byPattern('1110'))exclusions.push([...onlyA,joint].sort());
for(const left of byPattern('1100'))for(const right of byPattern('1010'))
 for(const skip of onlyA)exclusions.push([...onlyA.filter(x=>x!==skip),left,right].sort());
function prefer(arr,initial){
 const at=arr.findIndex(a=>a.join()===initial.join());
 assert(at>=0);arr.unshift(arr.splice(at,1)[0]);
}
prefer(pivots,D.switch.variants.map(v=>v.ticket));
prefer(exclusions,D.switch.fixed);
const relevant=[...new Set([...pivots.flat(),...exclusions.flat()])];
assert(relevant.every(id=>D.links[id]?.startsWith('https://github.com/')));
D.catalog={pivots,exclusions,rows:Object.fromEntries(relevant.map(id=>[id,T[id]]))};
for(const key of ['Verified','Multilingual']){
 const {systems,tickets}=data(key);
 const panel=evidence[key].panel;
 const rows=Object.fromEntries(panel.selected.map(id=>[id,tickets[id]]));
 D[key]={panel,systems,rows};
}
const script=read('view.js').replace('__DATA__',JSON.stringify(D));
assert(!script.includes('</script>'));
const nodes={};
let handler;
function node(id){return nodes[id]??={innerHTML:'',querySelector(){return {focus(){}}}}}
let change;
const env={document:{documentElement:{},getElementById:node,addEventListener(type,fn){
 if(type==='click')handler=fn;else if(type==='change')change=fn;
}}};
vm.runInNewContext(script,env);
const cores=new Set();
for(let i=0;i<pivots.length;i++)for(let j=0;j<exclusions.length;j++){
 const d=env.selection(i,j);
 const removed=[...pivots[i],...exclusions[j]].sort();
 assert.equal(new Set(removed).size,10);
 cores.add(removed.join());
 assert.deepEqual(Array.from(d.core.slice(0,4)),[377,377,377,377]);
 for(const [k,v] of d.variants.entries()){
  assert.equal(v.scores[k],378);
  assert.equal(Math.max(...v.scores.filter((_,m)=>m!==k)),377);
 }
}
assert.equal(cores.size,3450);
assert.deepEqual(JSON.parse(JSON.stringify(env.selection(0,0).variants)),D.switch.variants);
const start=node('app').innerHTML;
assert(start.includes('MiniMax M2.5 prend la tête'));
assert(!start.includes('undefined'));
function click(dataset){handler({target:{closest:()=>({dataset})}});}
for(const lang of ['fr','en']){
 assert.equal(env.document.documentElement.lang,lang);
 for(const [id,limit] of [['pivotSet',30],['fixedSet',115]]){
  for(let j=limit-1;j>=0;j--){
   change({target:{id,value:String(j)}});
   assert(!node('main').innerHTML.includes('undefined'));
  }
 }
 for(const pick of [-1,0,1,2,3,4]){
  click({pick:String(pick)});
  assert(!node('main').innerHTML.includes('undefined'));
  assert.equal((node('main').innerHTML.match(/class="score win"/g)||[]).length,pick===-1?0:1);
 }
 for(const suite of ['Verified','Multilingual']){
  click({suite});
  for(let i=0;i<11;i++){
   click({sys:String(i)});
   const score=D[suite].panel.equal;
   assert.equal(node('mini').innerHTML.split('<strong>'+score+'/'+score+'</strong>').length,2);
   click({flip:'1'});
   assert.equal(node('mini').innerHTML.split('<strong>'+score+'/'+D[suite].panel.minimum+'</strong>').length,12);
   assert(!node('mini').innerHTML.includes('undefined'));
  }
 }
 click({lang:'1'});
}
const html='<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>One Ticket · SWE-bench</title><style>'+read('style.css')+'</style></head><body><main id="app">'+start+'</main><script>'+script+'</script></body></html>';
fs.writeFileSync('index.html',html);
console.log('3,450 cores, 13,800 wins, two languages, 290 menu changes, 12 leaderboard and 88 small-panel states checked.');
