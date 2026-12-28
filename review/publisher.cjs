/* Summarize private scores in memory. Keep the local response map out of the export. */
const Publisher = (() => {
  function prepare(data, budget) {
    const {names, rows, scale, totals} = data;
    const groups = new Map();
    const leader = totals.reduce((best, x, i) => x>totals[best] ? i : best,0);
    for (const row of rows) {
      if (!groups.has(row.group)) {
        groups.set(row.group,{name:row.group,rows:0,passes:names.map(()=>0),yes:names.map(()=>false)});
      }
      const g=groups.get(row.group);
      g.rows++;
      row.values.forEach((v,i)=>{
        if (v !== 0n && v !== scale) throw Error('Expected binary scores (0 or 1).');
        if (v === scale) g.passes[i]++;
        if (v === 0n && row.values[leader]===scale) g.yes[i]=true;
      });
    }
    const packet={format:'one-ticket/1',budget,systems:[...names],
      groups:Array.from(groups.values(),g=>({name:g.name,rows:g.rows,passes:g.passes})),answers:[]};
    const fact = q=>groups.get(q.group).yes[names.indexOf(q.rival)];
    return {packet,fact};
  }
  return {prepare};
})();
if(typeof module!=='undefined' && module.exports)module.exports=Publisher;
