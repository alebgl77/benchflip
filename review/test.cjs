'use strict';
require('./test_blind.cjs');
const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs'),path=require('node:path');
const {js,html}=require('./build.cjs');
const V=require('./check.cjs');
const P=require('./publisher.cjs');
const CSV=require('../ui/engine.cjs');
const get=p=>fs.readFileSync(path.join(__dirname,p),'utf8');
const before=JSON.parse(get('before.json')),after=JSON.parse(get('after.json'));
const verified=CSV.parse(get('../examples/verified.csv'));
const source=P.prepare(verified,6);
assert.deepEqual(source.packet,before);
assert(source.fact(V.check(before).question));
assert.equal(V.check(after).status,'vulnerable');
assert(html.includes("connect-src 'none'"));
assert(!html.includes('__DEMO__'));
const handlers={},nodes={},urls=[];
function node(id){
  return nodes[id]??={id,innerHTML:'',textContent:'',click(){},addEventListener(key,fn){handlers[id+key]=fn}};
}
const env={navigator:{language:'fr-FR'},TextEncoder,TextDecoder,Blob,URL:{createObjectURL(blob){urls.push(blob);return 'blob:temp'},revokeObjectURL(){}},
  setTimeout(fn){fn()},document:{documentElement:{},getElementById:node,createElement:node,
    addEventListener(key,fn){handlers[key]=fn}}};
vm.runInNewContext(js,env);
const body=()=>node('body').innerHTML;
const click=id=>handlers.click({target:{closest(){return {id}}}});
async function load(name,raw){
  const event={target:{files:[{name,arrayBuffer:async()=>new TextEncoder().encode(raw),size:raw.length}]}};
  await handlers.filechange(event);
}
(async()=>{
  assert(body().includes('Indéterminé') && body().includes('Django'));
  click('reveal');
  assert(body().includes('Dépassement possible'));
  click('save');
  const exported=await urls.pop().text();
  assert.equal(exported,JSON.stringify(after));
  await load('downloaded.json',exported);
  assert(body().includes('Dépassement possible'));
  click('demo');click('restart');click('language');assert(body().includes('Undetermined'));
  click('reveal');assert(body().includes('Overtake possible'));
  await load('public.json',JSON.stringify(before));
  assert(body().includes('Export pending JSON')&&!body().includes('id="reveal"'));
  await load('scores.csv',get('../examples/verified.csv'));
  assert(body().includes('Answer from my CSV'));
  click('reveal'); click('save');assert.deepEqual(JSON.parse(await urls.pop().text()),after);
  node('budget').valueAsNumber=5;click('setBudget');assert(body().includes('Overtake ruled out'));
  await load('bad.json','{"budget":5,"budget":6}');assert(node('error').textContent.includes('Previous data still shown.'));
  assert(body().includes('Overtake ruled out'));
  await load('example.csv','task,group,A,B\nx,x,0.1,1\ny,x,1,0');assert(node('error').textContent.includes('Previous data still shown.'));
  assert(body().includes('Overtake ruled out'));
  await load('ev.csv','task,group,<b>unsafe</b>,B\nx,x,1,0\ny,x,1,1');
  assert(!body().includes('<b>unsafe</b>') && body().includes('&lt;b&gt;unsafe'));
  click('demo');click('language');assert(body().includes('Indéterminé'));
  console.log('Reader tested in two languages. CSV import, JSON import, export, reset, escaping and thresholds agree.');
})().catch(e=>{console.error(e);process.exitCode=1});
