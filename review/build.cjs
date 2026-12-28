'use strict';
const fs=require('node:fs');
const path=require('node:path');
const read=f=>fs.readFileSync(path.join(__dirname,f),'utf8').replace(/\r\n/g,'\n');
const demo=JSON.parse(read('after.json'));
const js=[read('check.cjs'),read('../ui/engine.cjs'),read('publisher.cjs'),
  read('page.js').replace('__DEMO__',()=>JSON.stringify(demo).replace(/</g,'\\u003c'))].join('\n');
if (/<\/script/i.test(js)) throw Error('unexpected script terminator');
const html=read('reviewer.html').replace('__CSS__',()=>read('reviewer.css')).replace('__JS__',()=>js);
if(html.includes('django__django-12406') || html.includes('django__django-11141'))
  throw Error('Demo should contain only aggregate counts and one answer');
fs.writeFileSync(path.join(__dirname,'One-Ticket-Review.html'),html);
module.exports={js,html};
