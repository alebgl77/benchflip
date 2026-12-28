'use strict';
const D=__DATA__;
let fr=typeof navigator==='undefined'||/^fr(-|$)/i.test(navigator.language), pivot=2, chosen=10, which='Verified', prune=true;
const byId=x=>document.getElementById(x);
const t=(a,b)=>fr?a:b;
const name=s=>s.replace(' (high)','');
const ref=i=>i.split('-').pop();
const repo=i=>i.split('__')[1].replace(/-\d+$/,'');
const link=i=>'<a href="'+D.links[i]+'" target="_blank" rel="noopener noreferrer">'+repo(i)+' #'+ref(i)+' ↗</a>';
const state=(on)=>' aria-pressed="'+on+'"';
let pivotSet=0, fixedSet=0;
function selection(i,j){
 const {pivots,exclusions,rows}=D.catalog;
 const fixed=exclusions[j], picks=pivots[i], full=D.switch.full;
 const omitted=[...picks,...fixed];
 const core=full.map((n,k)=>n-omitted.reduce((sum,id)=>sum+Number(rows[id][k]),0));
 const variants=picks.map((ticket,winner)=>({ticket,scores:core.map((v,k)=>v+Number(rows[ticket][k])),winner}));
 return {full,core,variants,fixed};
}
function explorer(){
 const menu=(id,size,on)=>'<select id="'+id+'">'+Array.from({length:size},(_,i)=>'<option value="'+i+'"'+(i===on?' selected':'')+'>'+(i+1)+' / '+size+'</option>').join('')+'</select>';
 return '<section><h3>'+t('3 450 variantes. Un ticket indispensable.','3,450 ways to do it. One indispensable task.')+'</h3><p>'+
 t('Pour que les quatre versions aient les mêmes nombres de tickets par dépôt, les quatre options doivent venir du même dépôt. Seul Django convient. Un seul de ses tickets permet au premier de l’archive de gagner seul face aux trois autres.','To keep the number of tasks per repository identical across all four versions, the four choices must come from the same repository. Only Django qualifies. Just one of its tasks gives the full-snapshot leader a solo win over the other three.')+' '+link('django__django-12406')+'</p><p>'+
 t('Explore les 30 groupes de quatre options et les 115 jeux de six exclusions fixes. Chaque combinaison recalcule les onze scores ci-dessus. Les variantes se recoupent fortement.','Explore 30 groups of four choices and 115 sets of six fixed omissions. Each combination recalculates all eleven scores above. The variants overlap heavily.')+'</p>'+
 '<div class="menus"><label>'+t('Groupe Django','Django group')+menu('pivotSet',30,pivotSet)+'</label><label>'+t('Exclusions fixes','Fixed omissions')+menu('fixedSet',115,fixedSet)+'</label></div><div id="live" aria-live="polite">'+explorerLinks()+'</div></section>';
}
function explorerLinks(){
 const d=selection(pivotSet,fixedSet);
 return '<p>'+t('Quatre choix','Four choices')+' · '+d.variants.map(s=>link(s.ticket)).join(' · ')+'</p><p>'+t('Six exclusions','Six omissions')+' · '+d.fixed.map(link).join(' · ')+'</p>';
}
function mainPanel(){
 const d=selection(pivotSet,fixedSet),systems=D.Verified.systems;
 const labels={
 12406:t('Choix dans un formulaire','Radio-button choices'),
 11141:t('Chargement des migrations','Migration loading'),
 16454:t('Sous-commandes en console','Command-line subparsers'),
 10097:t('Validation des URL','URL validation'),
 11400:t('Tri des filtres','Filter ordering'),
 11885:t('Suppression en cascade','Cascade deletion'),
 13512:t('Caractères Unicode','Unicode characters'),
 16256:t('Création asynchrone','Asynchronous creation'),
 16560:t('Code d’erreur','Validation error code'),
 12273:t('Copie de modèle','Model copying'),
 15973:t('Migration entre applications','Cross-app migration')};
 const txt=d.variants.map(s=>labels[ref(s.ticket)]);
 const full=pivot===4,core=pivot===-1;
 const v=full?d.full:core?d.core:d.variants[pivot].scores;
 const max=Math.max(...v),first=v.indexOf(max),wins=v.filter(x=>x===max).length;
 const buttons=d.variants.map((s,i)=>'<button data-pick="'+i+'"'+state(i===pivot)+'><b>Django #'+ref(s.ticket)+'</b><span>'+txt[i]+'</span></button>').join('');
 const status=core?t('Égalité entre quatre configurations','Four-way tie'):name(systems[first].name)+' '+t('prend la tête','takes the lead');
 const cards=v.slice(0,4).map((n,i)=>'<div class="score '+(n===max&&!core?'win':'')+'"><span>'+name(systems[i].name)+'</span><b>'+n+'<small> / '+(full?500:core?490:491)+'</small></b><em>'+ (core?t('Égalité','Tied'):full?t('Archive complète','Full snapshot'):n===max?t('Ticket résolu · +1','Resolved · +1'):t('Ticket non résolu','Unresolved'))+'</em></div>').join('');
 const row=(r,i)=>'<tr><td>'+r.name+'</td><td>'+d.full[i]+'</td><td>'+d.core[i]+'</td><td>'+v[i]+'</td></tr>';
 return '<div class="buttons">'+buttons+'</div><div class="shortcuts"><button data-pick="-1"'+state(core)+'>'+t('Les 490 en commun','Shared 490')+'</button><button data-pick="4"'+state(full)+'>'+t('Retour aux 500','Restore all 500')+'</button></div>'+
 '<div class="dark"><div class="head"><h2>'+status+'</h2><span>'+(core?'490':full?'500':'491')+' '+t('tickets','tasks')+'</span></div><div class="cards">'+cards+'</div><div class="hint">'+(core?t('Le tronc commun laisse les quatre premiers à 377.','All four leaders score 377 on the common core.'):full?t('Sur les 500 tickets, le meilleur total de la cohorte est 384.','The best full score in the cohort is 384 out of 500.'):t('Ticket ajouté','Added task')+' &nbsp; '+link(d.variants[pivot].ticket))+'</div></div>'+
 '<details><summary>'+t('Les 11 scores et les 10 tickets de la construction','All 11 scores and the 10 tasks used in the construction')+'</summary><div class="scroll"><table><thead><tr><th>'+t('Configuration','System')+'</th><th>500</th><th>490</th><th>'+t('Sélection','Selection')+'</th></tr></thead><tbody>'+systems.map(row).join('')+'</tbody></table></div><p>'+t('Les six exclusions fixes','Six fixed omissions')+'</p><p>'+d.fixed.map(link).join(' · ')+'</p><p>'+t('Les quatre options Django. Une seule est réintégrée à chaque fois.','Four Django options. Only one is added back at a time.')+'</p><p>'+d.variants.map(s=>link(s.ticket)).join(' · ')+'</p></details>';
}
function miniPanel(){
 const d=D[which],p=d.panel;
 const ids=p.selected, total=ids.length, target=p.equal;
 const used=prune?p.scenarios[chosen].kept:ids;
 const badges=ids.map((s,j)=>'<div class="tile '+(used.includes(s)?'':'omitted')+'"><b>'+(j+1)+'</b> '+link(s)+'<small>'+ (used.includes(s)?t('inclus','in'):t('écarté','out'))+'</small></div>').join('');
 const table=d.systems.map((r,i)=>'<tr class="'+(i===chosen?'focus':'')+'"><td><button class="pick" data-sys="'+i+'"'+state(i===chosen)+'>'+name(r.name)+'</button></td><td>'+String(r.score).replace('.',fr?',':'.')+' %</td>'+ids.map(x=>'<td class="'+(used.includes(x)?'':'off')+'">'+(d.rows[x][i]==='1'?'<b class="good">✓</b>':'<span class="bad">×</span>')+'</td>').join('')+'<td><strong>'+(prune?p.scenarios[chosen].scores[i]:p.equal)+'/'+used.length+'</strong></td></tr>').join('');
 return '<div class="shortcuts"><button data-suite="Verified"'+state(which==='Verified')+'>Verified · 7</button><button data-suite="Multilingual"'+state(which==='Multilingual')+'>Multilingual · 6</button></div>'+
 '<div class="minititle"><p><strong>'+(prune?name(d.systems[chosen].name)+' · '+target+'/'+target:t('Onze ex æquo','Eleven-way tie')+' · '+p.equal+'/'+total)+'</strong></p><button data-flip="1">'+(prune?t('Réintégrer les échecs','Restore failures'):t('Garder ses réussites','Keep its passes'))+'</button></div>'+
 '<div class="scroll"><table><thead><tr><th>'+t('Choisir une ligne','Pick a row')+'</th><th>'+t('Archive','Full')+'</th>'+ids.map((x,i)=>'<th>'+(i+1)+'</th>').join('')+'<th>'+t('Score','Score')+'</th></tr></thead><tbody>'+table+'</tbody></table></div>'+
 '<div class="tiny">'+t('✓ résolu · × non résolu · colonnes grisées exclues du score','✓ resolved · × unresolved · shaded columns excluded from scoring')+'</div><div class="tiles">'+badges+'</div><p>'+t('Avec les ','With the ')+p.remaining.size+t(' autres tickets, les 55 paires montrent encore des résultats opposés dans les deux sens.',' remaining tasks, all 55 pairs still have wins in both directions.')+'</p>';
}
function page(){
 return '<header><span>ONE TICKET &nbsp; / &nbsp; SWE-BENCH</span><button data-lang="1">'+(fr?'English':'Français')+'</button></header><h1>'+t('490 tickets en commun.<br>Le 491ᵉ choisit le vainqueur.','490 tasks in common.<br>One more picks the winner.')+'</h1>'+
 '<p class="deck">'+t('Choisis un ticket Django. Sur quatre variantes du même test, chacune des quatre premières configurations peut finir seule en tête.','Pick a Django task. Across four versions of the same test, each of the top four systems can finish first on its own.')+'</p>'+
 '<div class="note"><b>'+t('Sélection après observation.','Selected after seeing the results.')+'</b> '+t('Les résultats de 500 tickets sont publics. On en retient 490, puis on ajoute un ticket parmi quatre. Les neuf exclusions sont délibérées. Le classement officiel reste inchangé.','The 500 outcomes per system are public. We retain 490 tasks, then add one of four. Nine tasks are deliberately left out. The official leaderboard is unchanged.')+'</div>'+
 '<div id="main">'+mainPanel()+'</div>'+explorer()+
 '<section><h3>'+t('Pourquoi 490 est le maximum','Why 490 is the maximum')+'</h3><p>'+t('Avec un seul ajout binaire, seuls les premiers ex æquo peuvent gagner seuls. Au-delà de 490 tickets, le cinquième, qui plafonne à 364, ne peut rattraper le premier, qui conserve au moins 375 succès. Pour avoir quatre vainqueurs possibles, les quatre premiers doivent donc être à égalité.','Only tied leaders can become sole winners with one added binary task. Above 490 tasks, the fifth system tops out at 364, while the first retains at least 375. The original top four must therefore be tied.')+'</p><p>'+t('Le quatrième a 378 réussites sur 500 et doit en garder une hors du tronc pour pouvoir gagner. L’égalité est donc au plus à 377. Il faut écarter au moins sept réussites du premier, qui en avait 384, puis trois tickets distincts qu’il rate et qui permettent aux trois autres de gagner. Dix tickets restent hors du tronc.','The fourth system has 378 passes and needs one outside the core to win. The tie is at most 377. At least seven of the leader’s 384 passes must be outside the core, plus three distinct misses that let each other contender win. Ten tasks must remain outside.')+'</p></section>'+
 '<section><div class="eyebrow">02 / '+t('EXPÉRIENCE DE SÉLECTION','SELECTION EXPERIMENT')+'</div><h3>'+t('Onze systèmes. Une note. Onze profils.','Eleven systems. One score. Eleven profiles.')+'</h3><p>'+t('Ces petits tests ont été construits pour produire une égalité. Choisis une ligne pour conserver seulement les tâches réussies par ce système. Il gagne alors seul. Cette sélection ne mesure pas son niveau général.','These tiny tests were built to create a tie. Pick a row to keep only the tasks that system solved. It then wins alone. This selection does not measure general ability.')+'</p><div id="mini">'+miniPanel()+'</div></section>'+
 '<section><h3>'+t('Et si l’on tirait au hasard ?','What if tasks were removed at random?')+'</h3><p>'+t('Autre expérience, en partant des 500 tickets. Six exclusions ciblées suffisent pour qu’un autre système gagne seul. Cinq ne peuvent que combler les cinq réussites d’écart. Sur les 21 057 686 727 000 façons de retirer six tickets sans contrainte de projet, seules 1 065 363 donnent un autre vainqueur unique, soit environ une sur 19,8 millions. Cette fréquence ne concerne pas les variantes à 491 tickets.','A separate experiment starts from all 500 tasks. Six targeted omissions can give a different system a solo win. Five can only close the five-pass gap. Among 21,057,686,727,000 possible sets of six omissions with no repository constraints, 1,065,363 change the sole winner, about one in 19.8 million. This frequency does not describe the 491-task versions.')+'</p></section>'+
 '<footer><b>'+t('Données et limites','Data and limits')+'</b><p>'+t('Résultats archivés, une tentative par système et par ticket. Verified, 17 février 2026, mini-SWE-agent 2.0.0. Multilingual, 13 février 2026, 2.0.0a0. Les deux cohortes de onze diffèrent. Les scores des quatre premiers sont présentés dans l’ordre de l’archive. Aucun nouveau passage des modèles.','Archived results, one attempt per system and task. Verified, 17 February 2026, mini-SWE-agent 2.0.0. Multilingual, 13 February 2026, 2.0.0a0. The two groups of eleven differ. The top four appear in archive order. No model reruns.')+'</p><a href="https://github.com/SWE-bench/swe-bench.github.io/blob/3e09d1e57cdad5ac3aa2ff55bd38786d2e08ce4e/data/leaderboards.json">SWE-bench · GitHub</a> · <a href="https://www.swebench.com/">Leaderboard</a> · <a href="https://arxiv.org/abs/2508.11847">Related research</a></footer>';
}
function repaint(){
 document.documentElement.lang=fr?'fr':'en';
 byId('app').innerHTML=page();
}
document.addEventListener('change',e=>{
 const {id,value}=e.target;
 if(id==='pivotSet')pivotSet=Number(value);
 else if(id==='fixedSet')fixedSet=Number(value);
 else return;
 byId('main').innerHTML=mainPanel();
 byId('live').innerHTML=explorerLinks();
});
document.addEventListener('click',e=>{
 const b=e.target.closest('button');
 if(!b)return;
 const a=b.dataset;
 if('lang' in a){fr=!fr;repaint();return;}
 if('pick' in a){pivot=Number(a.pick);byId('main').innerHTML=mainPanel();byId('main').querySelector('[data-pick="'+pivot+'"]').focus({preventScroll:true});return;}
 if('suite' in a){which=a.suite;chosen=10;prune=true;}
 if('sys' in a){chosen=Number(a.sys);prune=true;}
 if('flip' in a)prune=!prune;
 byId('mini').innerHTML=miniPanel();
 const key=Object.keys(a)[0];
 if(['suite','sys','flip'].includes(key))byId('mini').querySelector('[data-'+key+'="'+a[key]+'"]').focus({preventScroll:true});
});
repaint();
