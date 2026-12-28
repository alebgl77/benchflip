'use strict';
const $ = id => document.getElementById(id);
const escapeText = x => String(x).replace(/[&<>"']/g, c => ({
  '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'
}[c]));
const builtins = {verified:'SWE-bench Verified', multilingual:'SWE-bench Multilingual', multiverse:'Multiverse'};
const samples = __SAMPLES__;
const license = __LICENSE__;
let french = typeof navigator==='undefined' || /^fr(-|$)/i.test(navigator.language);
const tr = (fr, en) => french ? fr : en;
const plural = (n, fr, en) => n+' '+tr(fr,en)+(n > 1 ? 's' : '');
const count = n => n.toLocaleString(french ? 'fr-FR' : 'en-US');
let key = 'verified', fileName = '', data = OneTicket.parse(samples.verified);
let direction = 'max', cap = null, budget = 6, chosen = null, slot = 1;
let result = OneTicket.audit(data), request = 0;
const source = () => key === 'custom' ? fileName : builtins[key];
function exact(value, scale) {
  if (value < 0n) return '-'+exact(-value, scale);
  const whole = value / scale;
  const digits = String(value % scale).padStart(String(scale).length-1,'0').replace(/0+$/,'');
  return String(whole)+(digits ? '.'+digits : '');
}
function mean(value, n) {
  const denominator = data.scale * BigInt(n);
  const abs = value < 0n ? -value : value;
  const rounded = (abs*1000000n + denominator/2n) / denominator;
  const approx = rounded*denominator !== abs*1000000n ? '≈ ' : '';
  return approx+(value < 0n ? '−' : '')+exact(rounded,1000000n).replace('.',tr(',','.'));
}
function narrative(d) {
  // Per-project four-bit cell counts for the first four columns.
  const groups = new Map();
  for (const row of d.rows) {
    if (!groups.has(row.group)) groups.set(row.group,new Array(16).fill(0));
    const index = row.values.slice(0,4).reduce((a,v) => 2*a+Number(v),0);
    groups.get(row.group)[index]++;
  }
  const sign = Array.from({length:16},(_,k) => {
    const ones = k.toString(2).replace(/0/g,'').length;
    return ones % 2 === 0 ? 1 : -1;
  });
  const possibilities = new Map();
  for (const [g, counts] of groups) {
    const minEven = Math.min(...counts.filter((_,i) => sign[i]===1));
    const minOdd = Math.min(...counts.filter((_,i) => sign[i]===-1));
    if (minEven+minOdd) possibilities.set(g,[-minEven,minOdd]);
  }
  const django = 'django__django';
  if (groups.size !== 12 || possibilities.size !== 1 ||
      String(possibilities.get(django)) !== '-1,1') throw Error('Verified snapshot mismatch');
  const choose = (n,k) => {
    let r=1;
    for(let i=1; i<=k; i++) r = r*(n-i+1)/i;
    return n>=k ? r : 0;
  };
  return [-1,0,1].map(delta => {
    const totals = new Array(16).fill(0);
    let groupsOfFour = 0, allPass = 0;
    for(const [g, original] of groups) {
      const v = original.map((x,i) => x+(g===django ? delta*sign[i] : 0));
      groupsOfFour += v[8]*v[4]*v[2]*v[1];
      v.forEach((x,i) => { totals[i] += x; });
      if(g===django) allPass = v[15];
    }
    const fixed = choose(totals[8]-1,5)*totals[14] +
                  choose(totals[8]-1,4)*totals[12]*totals[10];
    return {allPass,groupsOfFour,fixed,ways:groupsOfFour*fixed};
  });
}
const worlds = narrative(data);
function story() {
  const selected = worlds[slot];
  return '<section class="research"><div class="label">SWE-bench Verified &nbsp; / &nbsp; '+
    tr('Expérience distincte sur les données d’origine','Separate experiment on the source data')+
    '</div><h2>'+tr('Ce que les comparaisons à trois ne révèlent pas','What three-way comparisons miss')+'</h2>'+
    '<p>'+tr('Pour les quatre premiers de cette cohorte, conservons dans chacun des 12 dépôts tous les comptes de réussite et d’échec de chaque trio. Trois tableaux à quatre systèmes restent compatibles. Seul Django varie.',
    'For the top four systems in this cohort, keep every joint pass and fail count of each triple within each of the 12 repositories. Three four-system count tables remain possible. Only Django varies.')+'</p>'+
    '<p>'+tr('La question est différente du test de retrait. Combien de façons existe-t-il de garder 490 tickets en commun puis de choisir le 491ᵉ dans un même dépôt pour que chacun des quatre systèmes puisse gagner seul ?',
    'This is a different question from the omission test. How many ways can we keep 490 tasks in common, then pick one more task from a single repository so that each of the four systems can win alone?')+'</p>'+
    '<div class="worlds">'+worlds.map((w,i)=>'<button data-slot="'+i+'" aria-pressed="'+(slot===i)+'"><small>'+
      (i===1 ? tr('Table observée','Observed table') : tr('Table possible','Possible table'))+'</small><span>'+count(w.ways)+'</span>'+
      '<small>'+tr('constructions','constructions')+'</small><b>Django &nbsp; 1111 &nbsp;·&nbsp; '+w.allPass+'</b></button>').join('')+'</div>'+
    '<div class="equation" aria-live="polite">'+(selected.ways ?
      count(selected.groupsOfFour)+tr(' groupes de quatre tickets × ',' groups of four tasks × ')+count(selected.fixed)+tr(' choix des six exclusions fixes',' choices for the six fixed omissions')+' = <b>'+count(selected.ways)+'</b>' :
      tr('Aucun dépôt ne fournit les quatre tickets décisifs requis à cette taille.','No repository provides all four decisive tasks at this size.'))+'</div>'+
    '<p>'+tr('Un seul compte supplémentaire suffit à choisir entre les trois tableaux. Les quatre systèmes ont réussi ensemble 159 tickets Django, le profil 1111. Les autres tableaux sont hypothétiques. Chaque construction inclut six exclusions et quatre choix de ticket. Plusieurs constructions peuvent partager les mêmes 490 tickets.',
    'One additional count distinguishes the three tables. All four systems passed 159 Django tasks together, the 1111 pattern. The other two tables are hypothetical. Each construction specifies six omissions and four candidate tasks. Multiple constructions can have the same 490 tasks.')+'</p>'+
    '<p>'+tr('Les trois scénarios restent possibles même en ajoutant les 55 tableaux de paires des onze systèmes par dépôt. Si on fournit aussi tous les trios des onze systèmes, seul le scénario observé reste possible dans cette cohorte.',
    'All three scenarios survive adding every one of the 55 pair tables across eleven systems per repository. Adding all triples across the eleven systems leaves only the observed scenario in this cohort.')+'</p>'+
    '<p class="muted">'+tr('Ces décomptes ne donnent aucune probabilité. Les neuf exclusions de chaque variante à 491 tickets sont choisies après observation. Le classement officiel reste inchangé.',
    'These counts give no probabilities. Each 491-task version deliberately omits nine tasks after inspecting the data. The official ranking is unchanged.')+'</p></section>';
}
function help() {
  return '<details class="guide"><summary>'+tr('Format du CSV et méthode','CSV format and method')+'</summary><div class="guidebody"><pre>task,group,A,B,C\nitem-1,alpha,0.9,0.4,0.5\nitem-2,beta,0.1,0.4,0.2</pre><div><p>'+
    tr('CSV UTF-8, virgule comme séparateur, point décimal. La colonne group est facultative. Sans elle, toutes les tâches relèvent du même groupe. Chaque identifiant doit être unique. Fournis un nombre fini par système et par ligne.',
    'UTF-8 CSV with comma separators and decimal points. The group column is optional. Without it, all rows form one group. Each task ID must be unique. Supply a finite number per system and row.')+'</p><p>'+
    tr('La page accepte jusqu’à 5 Mio, 50 000 lignes, 256 systèmes et 250 000 scores. Les identifiants et noms sont limités à 512 caractères. Les nombres admettent une précision et une échelle maximale de 60.',
    'Page limits are 5 MiB, 50,000 rows, 256 systems and 250,000 scores. Use names and IDs up to 512 characters. Numeric precision and absolute scale are limited to 60.')+'</p><p>'+
    tr('Chaque ligne a le même poids. Pour chaque concurrent, l’outil classe les gains de retrait positifs, les cumule sous le plafond de chaque groupe, puis vérifie le premier dépassement strict. La comparaison emploie des entiers exacts. Seul l’affichage des moyennes est arrondi. Une égalité au départ suspend le calcul.',
    'Rows carry equal weight. For each challenger, the tool sorts positive omission gains, takes the largest within each group cap, and checks the first strict reversal. Comparisons use exact integers. Only displayed means are rounded. A tie for the initial lead pauses the calculation.')+'</p></div></div></details>';
}
function controls(){
  const option = (id,label,selected) => '<option value="'+id+'"'+(selected ? ' selected':'')+'>'+escapeText(label)+'</option>';
  const built = Object.entries(builtins).map(([id,label]) => option(id,label,key===id)).join('');
  return '<div class="controls"><label>'+tr('Tableau','Dataset')+'<select id="dataset">'+built+
    (key==='custom'?option('custom',fileName,true):'')+'</select></label><label>'+tr('Meilleur score','Best score')+
    '<select id="direction">'+option('max',tr('Plus élevé','Higher'),direction==='max')+
    option('min',tr('Plus faible','Lower'),direction==='min')+'</select></label>'+
    '<label>'+tr('Budget de retraits','Omission budget')+'<input type="number" id="budget" min="0" max="'+(data.rows.length-1)+'" step="1" value="'+budget+'" required></label>'+
    '<label>'+tr('Plafond par groupe','Cap per group')+'<input type="number" id="cap" min="0" max="'+data.rows.length+'" step="1" placeholder="'+tr('Aucun','Unlimited')+'" value="'+(cap===null?'':cap)+'"></label></div>';
}
function start() {
  document.documentElement.lang = tr('fr','en');
  $('language').textContent = tr('English','Français');
  $('filetext').textContent = tr('Importer un CSV','Import CSV');
  $('privacy').textContent = tr('Calcul local · Aucun envoi','Local analysis · No upload');
  $('headline').textContent = tr('Combien de retraits pour dépasser le premier ?','How many omissions would change the lead?');
  $('intro').textContent = tr('Sur des résultats déjà mesurés, cherche la plus petite sélection de lignes à écarter pour qu’un concurrent dépasse strictement le premier.',
    'Find the smallest set of recorded tasks whose omission lets any challenger strictly outrank the original leader.');
  $('settings').innerHTML = controls()+help();
  $('story').innerHTML = story();
  $('credit').innerHTML = '<details><summary>'+tr('Sources et conditions de réutilisation','Data sources and terms')+'</summary><p>'+
    tr('SWE-bench · mini-SWE-agent · Verified du 17 février 2026 et Multilingual du 13 février 2026. Une tentative enregistrée par tâche et par configuration. Les cohortes diffèrent. Aucune exécution supplémentaire.',
    'SWE-bench · mini-SWE-agent · Verified on February 17, 2026 and Multilingual on February 13, 2026. One recorded attempt per task and configuration. The cohorts differ. No reruns.')+'</p><code>SWE-bench/swe-bench.github.io @ 3e09d1e57cdad5ac3aa2ff55bd38786d2e08ce4e<br>data/leaderboards.json</code><p>'+
    tr('Multiverse · Middlehurst et al. (2026), arXiv 2603.20352. Moyenne des 71 jeux de données du fichier source, dont BenzeneConcentration_disc_nmv, signalé par les auteurs pour un risque de fuite de cible. Les groupes correspondent aux suffixes des noms. Le kit permet également un contrôle sur les 70 autres jeux.',
    'Multiverse · Middlehurst et al. (2026), arXiv 2603.20352. Mean over the 71 datasets in the source file, including BenzeneConcentration_disc_nmv, flagged by the authors for possible target leakage. Groups follow dataset suffixes. The kit includes a check on the remaining 70 datasets.')+'</p><code>aeon-toolkit/multiverse @ adc21c11e42c32ab981f7edb2b0d45e1a38f812a<br>results/multiverse/accuracy_mean.csv</code><pre>'+escapeText(license)+'</pre></details>';
  paint();
}
function paint() {
  const n = data.rows.length, names = data.names;
  const {ranking,leaders,minimum,comparisons} = result;
  const lead = leaders[0];
  const hasLead = leaders.length===1;
  const active = comparisons.find(c=>c.i===chosen) || comparisons.find(c=>c.minimum===minimum) || comparisons[0];
  const title = !hasLead ? tr('Égalité en tête','Tied leaders') :
    minimum===null ? tr('Aucun dépassement possible','No reversal possible') :
    minimum<=budget ? tr('Dépassement possible','Reversal possible') : tr('Budget insuffisant','Budget too small');
  const other = minimum===null ? null : comparisons.find(c=>c.minimum===minimum);
  const desc = !hasLead ? tr('Plusieurs systèmes partagent le meilleur score.','Several systems share the best score.') :
    !other ? tr('Le premier ne peut être dépassé avec ce plafond et au moins une ligne conservée.',
                'The leader cannot be overtaken under this cap while keeping at least one row.') :
    '<b>'+escapeText(names[other.i])+'</b>'+tr(' peut dépasser ',' can overtake ')+'<b>'+escapeText(names[lead])+'</b>'+tr(' avec ',' with ')+plural(minimum,'retrait','omission')+'.';
  $('metric').innerHTML = '<div class="context"><strong>'+escapeText(source())+'</strong><span>'+count(n)+' '+tr('lignes','rows')+' &nbsp;·&nbsp; '+names.length+' '+tr('systèmes','systems')+' &nbsp;·&nbsp; '+data.groupCount+' '+tr('groupe','group')+(data.groupCount>1?'s':'')+'</span></div>'+
    '<div class="hero"><div class="counter"><b>'+(minimum===null?'—':count(minimum))+'</b><span>'+tr('Minimum strict','Strict minimum')+'</span></div>'+
    '<div class="finding"><h2>'+title+'</h2><p>'+desc+'</p></div><div class="budget"><b>'+budget+' / '+n+'</b><span>'+tr('Budget sur le total','Budget over total')+'</span>'+
    '<div class="track"><div style="width:'+(100*budget/n)+'%"></div>'+(minimum===null?'':'<i style="left:'+(100*minimum/n)+'%"></i>')+'</div></div></div>';
  const line = (i,k) => {
    const c=comparisons.find(x=>x.i===i);
    const selected=active && i===active.i;
    const cell = !c ? (leaders.includes(i)?tr('En tête','Leader'):'—') : c.minimum===null?tr('Impossible','Impossible'):String(c.minimum);
    const css = !c ? '' : c.minimum!==null && c.minimum<=budget ? ' within':'';
    return '<tr class="'+(selected?'selected':'')+'"><td>'+(k+1)+'</td><td>'+
      (c ? '<button data-index="'+i+'" aria-pressed="'+selected+'">'+escapeText(names[i])+'</button>':escapeText(names[i]))+
      '</td><td>'+mean(data.totals[i],n)+'</td><td class="mincell'+css+'">'+cell+'</td></tr>';
  };
  $('board').innerHTML='<div class="tablebox"><h2>'+tr('Classement initial','Initial ranking')+'</h2><p>'+tr('Sélectionne une ligne pour voir les retraits.','Pick a challenger to see the omissions.')+'</p>'+
    '<div class="scroll"><table><thead><tr><th>#</th><th>'+tr('Système','System')+'</th><th>'+tr('Moyenne','Mean')+'</th><th>'+tr('Retraits min.','Min. drops')+'</th></tr></thead><tbody>'+ranking.map(line).join('')+'</tbody></table></div></div>'+
    '<aside>'+witness(active,lead,n)+'</aside>';
  $('export').textContent=tr('Exporter les résultats JSON','Export results as JSON');
  $('note').textContent=tr('Un dépassement concerne le premier initial et un concurrent. Un troisième système peut finir devant les deux. Les retraits sont délibérés et ne donnent aucune fréquence de changement au hasard.',
    'A reversal compares one challenger with the initial leader. A third system may finish ahead of both. Targeted omissions give no frequency for random changes.');
  $('disclosure').textContent=key==='multiverse'?tr('Ordre de préférence naturel de ce jeu : maximum. Une ligne représente un jeu de données. Le fichier inclut une ligne signalée pour risque de fuite de cible. Voir les sources.',
    'Higher is better in the original study. Each row represents one dataset. The table includes a row flagged for possible target leakage. See the sources.'):key!=='custom'&&direction==='min'?tr('Sur ce jeu, minimiser inverse volontairement le sens des réussites.','Minimizing on this table deliberately reverses the meaning of a pass.'):'';
}
function witness(c,lead,n){
  if(!c) return '<h2>'+tr('Pas de premier unique','No unique leader')+'</h2><p>'+tr('Aucune priorité arbitraire entre ex æquo.','No arbitrary ordering of tied leaders for the audit.')+'</p>';
  const title='<div class="label">'+tr('Exemple de retrait','Example omissions')+'</div><h2>'+escapeText(data.names[c.i])+'</h2>';
  if(c.minimum===null) return title+'<p>'+tr('Aucun ensemble de retraits autorisé ne suffit pour dépasser le premier.','No permitted omissions suffice to overtake the leader.')+'</p>';
  const left=n-c.minimum;
  return title+'<p>'+plural(c.minimum,'retrait','omission')+' · '+(c.minimum<=budget?tr('dans le budget','within budget'):tr('hors budget','over budget'))+'</p>'+
    '<div class="after"><small>'+tr('Moyennes sur ','Means over ')+left+tr(' lignes restantes',' remaining rows')+'</small>'+
    [lead,c.i].map(i=>'<div><span>'+escapeText(data.names[i])+'</span><b>'+mean(i===lead?c.leadAfter:c.otherAfter,left)+'</b></div>').join('')+'</div>'+
    '<div class="spread">'+tr('Avance exacte du concurrent en points cumulés','Exact challenger advantage in summed points')+'<br><b>'+
    escapeText(exact(c.improvement-c.gap,data.scale).replace('.',tr(',','.')))+'</b></div>'+
    '<div class="label">'+tr('Lignes exclues','Omitted rows')+'</div><ol>'+
    c.removed.slice(0,100).map(k=>'<li>'+escapeText(data.rows[k].id)+'</li>').join('')+'</ol>'+
    (c.minimum>100?'<p>'+tr('Les 100 premières exclusions sont affichées. La liste complète figure dans le JSON.','First 100 shown. The full list is in the JSON export.')+'</p>':'');
}
function download(){
  const report = {
    schema:'one-ticket-browser-v1', source:source(), direction, cap, budget,
    rows:data.rows.length, groups:data.groupCount, score:'unweighted mean', condition:'strictly outrank original unique leader',
    totals:result.ranking.map(i=>({system:data.names[i],sum:exact(data.totals[i],data.scale)})),
    leaders:result.leaders.map(i=>data.names[i]), minimum:result.minimum,
    challengers:result.comparisons.map(c=>({system:data.names[c.i],minimum:c.minimum,
      ...(c.minimum===null ? {} : {within_budget:c.minimum<=budget, kept:data.rows.length-c.minimum,
         original_leader_sum_after:exact(c.leadAfter,data.scale), challenger_sum_after:exact(c.otherAfter,data.scale),
         omitted:c.removed.map(k=>({task:data.rows[k].id,group:data.rows[k].group}))})}))
  };
  const blob=new Blob([JSON.stringify(report,null,2)],{type:'application/json'});
  const a=document.createElement('a');
  a.href=URL.createObjectURL(blob);
  a.download='one-ticket-results.json';
  a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),1000);
}
function apply(next,tag,file=''){
  data=next;key=tag;fileName=file;direction='max';cap=null;chosen=null;
  budget=Math.min(tag==='verified'?6:tag==='multiverse'?2:3,data.rows.length-1);
  result=OneTicket.audit(data);
  $('error').textContent='';
  start();
}
function update(){
  const b=$('budget'), g=$('cap');
  if(!b.checkValidity() || !g.checkValidity()){
    $('results').hidden=true;
    $('error').textContent=tr('Vérifie les limites du budget et du plafond. Le test doit garder au moins une ligne.',
      'Check budget and cap limits. At least one row must remain.');
    return;
  }
  $('results').hidden=false;
  $('error').textContent='';
  const newCap=g.value===''?null:g.valueAsNumber;
  const newDir=$('direction').value;
  budget=b.valueAsNumber;
  if(newCap!==cap || newDir!==direction){
    cap=newCap;direction=newDir;chosen=null;
    result=OneTicket.audit(data,direction,cap);
  }
  paint();
}
document.addEventListener('change',async e=>{
  const el=e.target;
  if(el.id==='upload' && el.files.length){
    const file=el.files[0];el.value='';
    const token=++request;
    try {
      if(file.size>OneTicket.maxBytes) throw Error(tr('Limite de 5 Mio.','5 MiB limit.'));
      const raw=await file.arrayBuffer();
      if(token!==request)return;
      const text=new TextDecoder('utf-8',{fatal:true}).decode(raw);
      apply(OneTicket.parse(text),'custom',file.name);
      $('results').hidden=false;
    } catch(err){
      if(token!==request)return;
      $('error').textContent=tr('Import refusé. Tableau précédent conservé. ','Import rejected. Previous table retained. ')+
        (french?err.message:err.en||err.message);
    }
  } else if(el.id==='dataset' && builtins[el.value]){
    request++;apply(OneTicket.parse(samples[el.value]),el.value);$('results').hidden=false;
  } else if(el.id==='direction')update();
});
document.addEventListener('input',e=>{
  if(['budget','cap'].includes(e.target.id))update();
});
document.addEventListener('click',e=>{
  const b=e.target.closest('button');
  if(!b)return;
  const focus=s=>document.querySelector(s)?.focus({preventScroll:true});
  if(b.id==='language'){french=!french;$('results').hidden=false;$('error').textContent='';start();}
  else if(b.id==='pick')$('upload').click();
  else if(b.id==='export')download();
  else if(b.dataset.slot!==undefined){slot=Number(b.dataset.slot);$('story').innerHTML=story();focus('[data-slot="'+slot+'"]');}
  else if(b.dataset.index!==undefined){
    const y=document.querySelector('.scroll').scrollTop;
    chosen=Number(b.dataset.index);paint();
    document.querySelector('.scroll').scrollTop=y;
    focus('[data-index="'+chosen+'"]');
  }
});
start();
