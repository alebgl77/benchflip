'use strict';
const assert = require('node:assert/strict');
const vm = require('node:vm');
const {parse,audit,maxBytes} = require('./engine.cjs');
const {js,datasets,html} = require('./build.cjs');
assert(!html.includes('__SAMPLES__') && !html.includes('__SCRIPT__'));
assert(!/<(?:script|img|iframe)\s+src=/i.test(html));
assert(html.includes("connect-src 'none'"));
const bad = [
  '', 'task,A,B', 'task,A,A\na,1,2', 'task,task,A,B\na,a,1,2',
  'task,A\na,2', 'task,A,B\nx,,0', 'task,A,B\nx,0,NaN', 'task,A,B\nx,0,inf',
  'task,A,B\nx,1,2\nx,2,1', 'task,A,B\nx,"1"!,2','task,A,B\nx,1",2',
  'task,A,B\nx,1,"2', 'task,A,B\nx,1,2,','task,A,B\n,0,1','task,A,B\nx,1e61,0',
  'task,A,B\nx,1e-61,0','task,A,B\nx,1e-9999,0','task,A,B\n  x,1,2','task,A,B\nx,0,1\n\n',
  'task,A,B\nx,1,2\n\nz,1,3', 'task,group,A,B\nx,,1,2','task,A,B\n\u202ety,0,1',
  'task,A,B\nx,'+'2'.repeat(61)+',2', 'x'.repeat(maxBytes+1)
];
for(const input of bad)assert.throws(()=>parse(input));
const csv=parse('\ufeff"A,B",task,"X""Y",group\r\n+.5e1,"u,1",-1e-1,Z\r\n-1.0,u2,7.,G\r\n');
assert.deepEqual(csv.names,['A,B','X"Y']);
assert.equal(csv.rows[0].id,'u,1');
assert.deepEqual(csv.totals,[40n,69n]);
assert.deepEqual(parse('task,X,Y\n1,1e60,1e-60').totals,[10n**120n,1n]);
assert.deepEqual(audit(parse('task,A,B\nx,1,0\ny,0,1')).leaders,[0,1]);
assert.equal(audit(parse('task,A,B\nx,1,0\ny,0,0')).minimum,null);
assert.equal(audit(parse('task,A,B\nx,1,0\ny,0,1\nz,1,0')).minimum,2);
assert.equal(audit(parse('task,A,B\nx,1,0\ny,0,1\nz,1,0'),'max',1).minimum,null);
assert.throws(()=>audit(csv,'max',-1));
assert.throws(()=>audit(csv,'bad'));
assert.deepEqual(audit(parse('task,X,Y\nx,.10000000000000001,.1\ny,.1,.1')).leaders,[0]);

// Direct all-subset oracle, no use of prefix gains or scale arithmetic.
let seed=91234;
function int(n) {seed=(Math.imul(seed,1664525)+1013904223)>>>0; return (seed>>>7)%n;}
let checks=0;
for(let s=0;s<256;s++){
  const n=1+int(8), m=2+int(4);
  const sample=Array.from({length:n},(_,i)=>[
    'x'+i,'group'+int(3),...Array.from({length:m},()=>int(17)-8)
  ]);
  const labels=Array.from({length:m},(_,j)=>'model'+j);
  const d=parse([['task','group',...labels],...sample].map(r=>r.join(',')).join('\n'));
  for(const direction of ['max','min'])for(const cap of [null,0,1,2]){
    const r=audit(d,direction,cap);
    const sign=direction==='max'?1:-1;
    const sums=kept=>labels.map((_,j)=>sign*kept.reduce((a,row)=>a+row[2+j],0));
    const full=sums(sample);
    const best=Math.max(...full);
    const leaders=labels.map((_,j)=>j).filter(j=>full[j]===best);
    assert.deepEqual(r.leaders,leaders);
    checks++;
    if(leaders.length>1){assert.equal(r.minimum,null);continue;}
    const a=leaders[0];
    const expected=labels.map(()=>Infinity);
    for(let mask=0;mask<(1<<n)-1;mask++){
      const kept=[], groups={};
      for(let i=0;i<n;i++){
        const g=sample[i][1];
        if(mask>>i&1)groups[g]=(groups[g]||0)+1;else kept.push(sample[i]);
      }
      if(cap!==null && Object.values(groups).some(x=>x>cap))continue;
      const scores=sums(kept);
      for(let j=0;j<m;j++)if(scores[j]>scores[a])expected[j]=Math.min(expected[j],n-kept.length);
    }
    const opt=Math.min(...expected);
    assert.equal(r.minimum,Number.isFinite(opt)?opt:null);
    for(const o of r.comparisons){
      assert.equal(o.minimum,expected[o.i]===Infinity?null:expected[o.i]);
      if(!o.minimum)continue;
      const kept=sample.filter((_,i)=>!o.removed.includes(i)), vals=sums(kept);
      assert.equal(kept.length,n-o.minimum);
      assert(vals[o.i]>vals[a]);
      assert.equal(o.leadAfter,BigInt(sign*vals[a]));
      assert.equal(o.otherAfter,BigInt(sign*vals[o.i]));
    }
  }
}
assert.equal(checks,2048);
console.log(checks+' exhaustive small-table comparisons passed.');

// Exercise the emitted page in a deliberately small document double.
const elements={}, handlers={};
const node=id=>elements[id]??={id,innerHTML:'',textContent:'',value:'',scrollTop:0,focus(){},
  checkValidity(){return true},get valueAsNumber(){return Number(this.value);}};
const document={documentElement:{},getElementById:node,querySelector:node,
  addEventListener(type,f){handlers[type]=f;}};
const sandbox={document,TextEncoder,TextDecoder};
const context=vm.createContext(sandbox);
const run=code=>vm.runInContext(code,context);
run(js);
const click=(id,props={})=>handlers.click({target:{closest:()=>({id,dataset:props})}});
assert.deepEqual(Array.from(run('worlds.map(w=>w.ways)')),[39744,3450,0]);
assert.deepEqual(Array.from(run('worlds.map(w=>w.allPass)')),[158,159,160]);
const menu=(id,value)=>handlers.change({target:{id,value}});
(async()=>{
  for(const lang of ['fr','en']){
    assert.equal(document.documentElement.lang,lang);
    for (let j=0;j<3;j++) {
      click('',{slot:String(j)});
      assert(!node('story').innerHTML.includes('undefined'));
    }
    for(const [key,threshold] of Object.entries({verified:6,multilingual:3,multiverse:2})){
      await menu('dataset',key);
      assert.equal(run('result.minimum'),threshold);
      for(const c of run('result.comparisons')){
        click('',{index:String(c.i)});
        assert(!node('board').innerHTML.includes('undefined'));
        assert(node('board').innerHTML.includes('aria-pressed="true"'));
      }
      node('direction').value='max';node('budget').value='1';node('cap').value='0';
      handlers.input({target:node('cap')});
      assert.equal(run('result.minimum'),null);
      node('cap').value='';node('direction').value='min';
      await menu('direction','min');
      assert.equal(run('result.direction'),'min');
    }
    click('language');
  }
  const upload=async(text)=>handlers.change({target:{id:'upload',files:[
    {name:'<b>file</b>',size:text.length,arrayBuffer:async()=>new TextEncoder().encode(text)}
  ]}});
  await upload('task,<svg>,B\n<img>,2,0\nq,0,1');
  assert.equal(run('result.minimum'),1);
  assert(!node('board').innerHTML.includes('<img>'));
  assert(!node('board').innerHTML.includes('<svg>'));
  assert(!node('metric').innerHTML.includes('<b>file</b>'));
  await upload('task,A,B\nx,0,1\nx,0,1');
  assert(node('error').textContent.includes('refusé'));
  assert.equal(run('result.minimum'),1);
  console.log('Page logic passed for both languages, all 3 examples, 3 marginal tables and CSV imports.');
})().catch(err=>{console.error(err);process.exitCode=1;});
