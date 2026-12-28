'use strict';
const fs = require('node:fs');
const path = require('node:path');
const read = name => fs.readFileSync(path.join(__dirname,name),'utf8').replace(/\r\n/g,'\n');
const examples = fs.existsSync(path.join(__dirname,'../examples/verified.csv')) ? '../examples/' : '../ot/examples/';
const datasets = Object.fromEntries(['verified','multilingual','multiverse'].map(
  key=>[key,read(examples+key+'.csv')]));
const literal = x => JSON.stringify(x).replace(/</g,'\\u003c');
const js = read('engine.cjs') + '\n' + read('audit.js')
  .replace('__SAMPLES__',()=>literal(datasets))
  .replace('__LICENSE__',()=>literal(read(examples+'LICENSE-multiverse.txt')));
if(/<\/script/i.test(js)) throw Error('unexpected script terminator');
const html = read('template.html')
  .replace('__STYLES__',()=>read('style.css'))
  .replace('__SCRIPT__',()=>js);
const target = path.join(__dirname,'One-Ticket-Audit.html');
fs.writeFileSync(target,html);
console.log('Built One-Ticket-Audit.html, '+fs.statSync(target).size+' bytes.');
module.exports = {html, js, datasets};
