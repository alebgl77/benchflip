'use strict';
const demoPacket = __DEMO__;
const $ = id=>document.getElementById(id);
const esc = x=>String(x).replace(/[&<>"']/g,k=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[k]));
const L = (frText,enText)=>fr?frText:enText;
let fr=typeof navigator!=='undefined' && /^fr(-|$)/i.test(navigator.language);
let mode='demo', readToken=0, fact=null, packet, original, fileName='';
const groupLabel=s=>mode==='demo' ? (s==='django__django'?'Django':s.split('__').pop()) : s;
const group=s=>esc(groupLabel(s));
const fmt=n=>Number(n).toLocaleString(fr?'fr-FR':'en-US');
const sizeText=(n,a,b)=>fmt(n)+' '+L(a,b)+(n>1?'s':'');
const short=s=>esc(mode==='demo'?s.replace(' (high)',''):s);
function setState(next,kind,answer,name=''){
  Verdict.check(next);
  packet=next; original=next; mode=kind; fact=answer; fileName=name;
  $('error').textContent=''; render();
}
function reset(){
  readToken++;
  setState({...demoPacket,answers:[]},'demo',q=>{
    const a=demoPacket.answers[0];
    if(q.rival!==a.rival || q.group!==a.group)throw Error('Inconsistent example.');
    return a.yes;
  });
}
function stateName(s){
  return ({stable:L('Dépassement exclu','Overtake ruled out'),vulnerable:L('Dépassement possible','Overtake possible'),
    undetermined:L('Indéterminé','Undetermined')})[s];
}
function badge(s){return '<span class="pill '+s+'">'+stateName(s)+'</span>';}
function score(i){return packet.groups.reduce((s,g)=>s+g.passes[i],0);}
function question(q,leader){
  return L('Dans '+group(q.group)+', '+short(leader)+' a-t-il réussi au moins une tâche que '+short(q.rival)+' a manquée ?',
    'In '+group(q.group)+', did '+short(leader)+' pass at least one task missed by '+short(q.rival)+'?');
}
function exposure(){
  const fixed=packet.groups.reduce((s,g)=>s+g.rows*g.passes.filter(v=>v===0||v===g.rows).length,0);
  return L('Les totaux extrêmes permettent déjà de déduire '+fmt(fixed)+' résultats individuels si la composition des groupes est connue. Vérifiez les libellés et les petits groupes avant de partager le JSON.',
    'Extreme totals alone determine '+fmt(fixed)+' individual outcomes if group membership is known. Review labels and small groups before sharing the JSON.');
}
function right(r,c){
  const q=r.question;
  if(q)return '<div class="subtitle">'+L('La prochaine question','The next question')+'</div><p>'+question(q,r.leader)+'</p>'+
    (fact?'<button id="reveal">'+(mode==='demo'?L('Lire la réponse archivée','Reveal the archived answer'):L('Répondre depuis mon CSV','Answer from my CSV'))+' &nbsp; →</button>':
    '<button id="request">'+L('Exporter le dossier en attente','Export pending JSON')+'</button>')+
    '<small>'+ (mode==='demo'?L('La question est choisie à partir des seuls totaux.','Only the totals determine which question comes first.'):
     L('Ordre fixé par les scores, puis la taille des groupes.','Question order uses totals, then group sizes.'))+'</small>';
  const solved=r.status==='vulnerable';
  let explanation;
  if(solved){
    explanation=L('Retirer une réussite propre au leader dans chacun de ces '+c.threshold+' groupes suffit à combler les '+c.margin+' points d’écart et à passer devant.',
      'Removing one leader-only pass from each of these '+c.threshold+' groups closes the '+c.margin+'-point gap and puts the challenger ahead.');
  }else explanation=L('Aucun concurrent ne peut dépasser strictement le premier sous ces contraintes. Une égalité peut rester possible.',
    'No rival can strictly overtake the leader under these constraints. A tie can still be possible.');
  return '<div class="subtitle">'+(mode==='demo'?L('Réponse pour Django · Oui','Django answer · Yes'):L('Conclusion','Conclusion'))+'</div><p>'+explanation+'</p>'+
    (packet!==original?'<button id="restart">'+L('Revenir au départ','Reset evidence')+'</button>':'')+
    '<small>'+L('Cette conclusion dépend des déclarations du producteur.','This conclusion depends on the reported facts.')+'</small>';
}
function spotlight(r){
  const c=r.rivals.find(x=>x.status===r.status)||r.rivals[0];
  const k=c.threshold, enough=c.lower>=k && packet.budget>=k;
  const slots=k<=16 && r.status!=='stable' ? '<div class="flow" aria-hidden="true">'+
    Array.from({length:k},(_,i)=>'<div class="block '+(i>=c.lower?'free':mode==='demo'&&i===5?'opening':'')+'">'+(i<c.lower?'✓':'?')+'</div>').join('')+'</div>':'';
  const title=short(c.name)+(enough?L(' peut passer devant.',' can overtake the leader.'):
   r.status==='stable'?L(' reste derrière ou à égalité.',' can at most tie.'):L(' a besoin de '+k+' groupes.',' needs '+k+' groups.'));
  let copy=L('Groupes qui offrent une occasion de rattraper un point', 'Groups with a one-point opportunity');
  const status=L(fmt(c.lower)+' garantis sur '+fmt(c.upper)+' possibles.',fmt(c.lower)+' guaranteed out of '+fmt(c.upper)+' possible.');
  const guaranteed=c.guaranteed.slice(0,Math.min(k,16)).map(group).join(' · ');
  return '<section class="verdict" aria-live="polite"><div class="left">'+badge(r.status)+'<h2>'+title+'</h2>'+
   '<div class="subtitle">'+copy+'</div>'+slots+'<b>'+status+'</b>'+(guaranteed?'<p>'+guaranteed+(Math.min(c.lower,k)>16?' …':'')+'</p>':'')+
   '</div><div class="right">'+right(r,c)+'</div></section>';
}
function twins(){
  const p={...demoPacket,answers:[]};
  const total=p.groups.reduce((n,g)=>n+g.rows*p.systems.length,0);
  const cell=(title,first,second,why)=>'<div class="half"><h3>'+title+'</h3><div class="swap"><span>'+L('Tâches fictives','Fictional tasks')+'</span><b>α</b><b>β</b><span>Claude 4.5 Opus</span><b>1</b><b>0</b><span>Gemini 3 Flash</span><i>'+first+'</i><i>'+second+'</i></div><p>'+why+'</p></div>';
  return '<details id="twins"><summary>'+L('Deux résultats sur '+fmt(total)+' changent. Le verdict s’inverse.','Change two of '+fmt(total)+' results and the verdict flips.')+'</summary>'+
   '<p>'+L('Voici deux tableaux fictifs compatibles avec les totaux de départ. Dans chacun, toutes les autres occasions incertaines sont absentes. On échange seulement deux résultats de Gemini sur deux tâches Django. Les scores par dépôt ne bougent pas.',
   'Two hypothetical matrices fit the original totals. In both, all other uncertain opportunities are absent. Swap only two Gemini outcomes on two Django tasks. Repository scores stay the same.')+'</p>'+
   '<div class="grid">'+cell(L('A · Cinq groupes','A · Five groups'),1,0,L('Aucun concurrent ne peut dépasser le premier.','No rival can overtake the leader.'))+
   cell(L('B · Six groupes','B · Six groups'),0,1,L('La tâche α donne à Gemini la sixième occasion.','Task α gives Gemini the sixth opportunity.'))+'</div>'+
   '<p class="caption">'+L('1 signifie réussite et 0 échec. Ces tableaux illustrent une ambiguïté, sans simuler de nouvelles évaluations. Ils ne décrivent pas deux versions de l’archive.',
   '1 means pass and 0 means fail. These examples illustrate ambiguity. Neither is presented as a new benchmark run.')+'</p></details>';
}
function details(r){
  const cols=x=>'<tr>'+x.map(c=>'<th>'+c+'</th>').join('')+'</tr>';
  const rivalRows=r.rivals.map(c=>'<tr><td>'+esc(c.name)+'</td><td>'+fmt(c.margin)+'</td><td>'+fmt(c.threshold)+'</td><td>'+fmt(c.lower)+'–'+fmt(c.upper)+'</td><td>'+stateName(c.status)+'</td></tr>').join('');
  const table='<details><summary>'+L('Vérifier chaque concurrent','Review each challenger')+'</summary><div class="table"><table>'+
    '<thead>'+cols([L('Concurrent','Challenger'),L('Écart','Gap'),L('Seuil','Needed'),L('Groupes','Groups'),L('Verdict','Verdict')])+'</thead><tbody>'+rivalRows+'</tbody></table></div>'+
    '<p class="caption">'+L('La plage donne le minimum et le maximum de groupes où le leader a au moins une réussite que le concurrent a manquée. Le budget s’applique ensuite.','The range counts groups where the leader could have a pass missed by the rival, from guaranteed to possible. The budget then caps the total.')+'</p></details>';
  const lead=packet.systems.indexOf(r.leader);
  const chosen=r.question?.rival||r.rivals.find(c=>c.status===r.status)?.name||r.rivals[0].name;
  let j=packet.systems.indexOf(chosen);
  const groupRows=packet.groups.slice(0,150).map(g=>'<tr class="'+(g.passes[lead]>g.passes[j]?'hot':'')+'"><td>'+esc(g.name)+'</td><td>'+fmt(g.rows)+'</td><td>'+fmt(g.passes[lead])+'</td><td>'+fmt(g.passes[j])+'</td></tr>').join('');
  return table+'<details><summary>'+L('Recompter les groupes','Count the groups')+'</summary><p>'+L('Une ligne verte garantit une réussite du premier que son concurrent a manquée, par simple différence des totaux. Les autres lignes peuvent nécessiter une question.','Each green row guarantees a leader-only pass by comparing totals alone. Other rows may require a question.')+'</p>'+
    '<div class="table"><table><thead>'+cols([L('Groupe','Group'),L('Tâches','Tasks'),esc(r.leader),esc(chosen)])+'</thead><tbody>'+groupRows+'</tbody></table></div>'+
    (packet.groups.length>150?'<p>'+L('150 premiers groupes affichés.','First 150 groups shown.')+'</p>':'')+'</details>'+
    (r.answers?'<details><summary>'+L('Réponses transmises','Supplied answers')+'</summary><ol>'+packet.answers.slice(0,100).map(a=>'<li>'+question(a,r.leader)+' <b>'+(a.yes?L('Oui','Yes'):L('Non','No'))+'</b></li>').join('')+'</ol>'+
    (r.answers>100?L('100 premières réponses.','First 100 replies.'):'')+'</details>':'');
}
function render(){
  const r=Verdict.check(packet), lead=packet.systems.indexOf(r.leader);
  const count=packet.groups.reduce((v,g)=>v+g.passes[lead],0);
  const worst=r.status==='undetermined'?r.rivals.filter(c=>c.status==='undetermined').reduce((a,c)=>a+c.upper-c.lower,0):0;
  document.documentElement.lang=fr?'fr':'en';
  $('language').textContent=fr?'English':'Français';
  $('open').textContent=L('Ouvrir CSV / JSON','Open CSV / JSON');
  const headline=mode==='demo'?L('Six retraits suffisent-ils à dépasser le premier ?','Can six omissions change who leads?'):
   L('Le premier peut-il être dépassé ?','Can the leader be overtaken?');
  const caption=L('Sur les '+fmt(r.rows)+' tâches, '+short(r.leader)+' arrive en tête avec '+fmt(count)+' réussites. Retirons au plus '+fmt(packet.budget)+' tâches communes, une par groupe au maximum. Une égalité ne compte pas.',
    short(r.leader)+' leads with '+fmt(count)+' passes on '+fmt(r.rows)+' tasks. Allow up to '+fmt(packet.budget)+' shared omissions, at most one per group. A tie does not count.');
  const context=mode==='demo'?'SWE-bench Verified · mini-SWE-agent 2.0.0 · 2026-02-17':esc(fileName);
  const controls=mode==='csv'?'<div class="switches"><label>'+L('Budget de retraits','Omission budget')+' <input id="budget" type="number" min="0" max="'+(r.rows-1)+'" value="'+packet.budget+'"></label><button id="setBudget">'+L('Recalculer','Recalculate')+'</button></div>':'';
  $('body').innerHTML='<section class="hero"><div class="source">'+context+' · '+sizeText(packet.systems.length,'système','system')+' · '+sizeText(r.groups,'groupe','group')+'</div><h1>'+headline+'</h1><p>'+caption+'</p>'+controls+'</section>'+spotlight(r)+
   '<div class="actions"><button id="save">'+L('Exporter les preuves JSON','Export JSON evidence')+'</button><span>'+L('Réponses fournies','Answers received')+' · '+r.answers+' &nbsp; '+L('Encore nécessaires au pire','Worst case remaining')+' · '+worst+'</span></div>'+
   '<p class="risk">'+exposure()+'</p>'+(mode==='demo'?twins():'')+details(r)+
   '<details><summary>'+L('Utiliser mes données','Use my own data')+'</summary><p>'+L('Importez un CSV binaire avec une tâche par ligne, un groupe par tâche et au moins deux systèmes. Les 1 indiquent les réussites. Les tâches doivent être les mêmes pour tous les systèmes.','Import a binary CSV with one row per task, one group per row and at least two systems. A 1 indicates a pass. Every system must face the same tasks.')+'</p><pre>task,group,A,B\nx,g1,1,0\ny,g2,1,0\nz,g2,0,1</pre>'+
   '<p>'+L('Le producteur répond localement depuis son CSV. Un lecteur ouvre le fichier JSON reçu pour refaire le calcul. Si une question reste ouverte, il peut transmettre le JSON au producteur. Les totaux et les réponses sont déclaratifs. L’outil ne vérifie ni les notes d’origine ni leur provenance.',
   'The publisher answers locally from a CSV. A reader opens the JSON to recompute the verdict. If a question remains, the reader can return the JSON to the publisher. Scores and answers are assertions. This tool does not authenticate grading or provenance.')+'</p>'+
   '<p>'+L('La démo utilise uniquement des totaux et une réponse calculés depuis l’archive. Son ordre de questions a été conçu après observation des données. Ce test de sensibilité ne donne aucune probabilité de renversement.',
   'The demo uses only totals and one answer calculated from the archive. Its query order was designed retrospectively. This sensitivity check provides no probability of a reversal.')+'</p></details>'+
   '<div class="foot"><span>'+L('Calcul local dans votre navigateur. Aucun envoi de fichier.','Computed in your browser. No file upload.')+'</span><a target="_blank" rel="noopener noreferrer" href="https://github.com/SWE-bench/swe-bench.github.io/blob/3e09d1e57cdad5ac3aa2ff55bd38786d2e08ce4e/data/leaderboards.json">'+L('Source de l’exemple','Example source')+' ↗</a><a target="_blank" rel="noopener noreferrer" href="https://creativecommons.org/licenses/by-nc/4.0/">SWE-bench · CC BY-NC 4.0</a></div>';
}
const MAX_BYTES=5*1024*1024;
function download(){
  const a=document.createElement('a');
  const blob=new Blob([JSON.stringify(packet)],{type:'application/json'});
  if(blob.size>MAX_BYTES)throw Error(L('Le JSON dépasse 5 Mio. Utilisez la CLI.','JSON exceeds 5 MiB. Use the CLI.'));
  a.href=URL.createObjectURL(blob);
  a.download='benchflip-review.json';a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),1200);
}
function error(e,importing=false){
  const failure=importing?L('Import refusé. Les données précédentes restent affichées. ','Import rejected. Previous data still shown. '):L('Échec du contrôle. ','Check failed. ');
  $('error').textContent=failure+((!fr && e.en) || e.message);
}
document.addEventListener('click',e=>{
  const id=e.target.closest('button')?.id;
  try{
    if(id==='demo')reset();
    if(id==='language'){fr=!fr;render();}
    if(id==='open')$('file').click();
    if(id==='save'||id==='request')download();
    if(id==='reveal' && fact){
      const q=Verdict.check(packet).question;
      if(!q)return;
      const next={...packet,answers:[...packet.answers,{...q,yes:fact(q)}]};
      Verdict.check(next); packet=next;render();
    }
    if(id==='restart'){packet=original;render();}
    if(id==='setBudget')setState({...packet,budget:$('budget').valueAsNumber,answers:[]},'csv',fact,fileName);
  }catch(err){error(err);}
});
$('file').addEventListener('change',async e=>{
  const f=e.target.files[0]; if(!f)return;
  e.target.value='';
  const ticket=++readToken;
  try{
    if(f.size>MAX_BYTES)throw Error('5 MiB maximum');
    const raw=new TextDecoder('utf-8',{fatal:true}).decode(await f.arrayBuffer());
    if(ticket!==readToken)return;
    if(/\.csv$/i.test(f.name)){
      const data=BenchFlip.parse(raw);
      if(!data.grouped)throw Error('Expected task,group,A,B,...');
      const {packet:p,fact:fn}=Publisher.prepare(data,Math.min(6,data.rows.length-1));
      setState(p,'csv',fn,f.name);
    }else setState(Verdict.parse(raw),'json',null,f.name);
  }catch(err){if(ticket===readToken)error(err,true);}
});
const INITIAL_PACKET = null;
if(INITIAL_PACKET===null)reset();
else setState(INITIAL_PACKET,'json',null,'BenchFlip · JSON');
