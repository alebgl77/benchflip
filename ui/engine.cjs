/* Exact binary and decimal score audit. All decisions use scaled integers. */
'use strict';
const BenchFlip = (() => {
  const maxBytes = 5 * 1024 * 1024;
  function fail(fr, en) { throw Object.assign(new Error(fr), {en}); }

  // Quoted CSV with embedded delimiters, CRLF and escaped quotes. Reject stray quotes.
  function records(text) {
    if (typeof text !== 'string' || new TextEncoder().encode(text).length > maxBytes)
      fail('Fichier vide ou trop volumineux.', 'Missing or oversized file.');
    text = text.replace(/^\uFEFF/, '');
    const result = [];
    let i = 0, cells = 0;
    while (i < text.length) {
      const row = [];
      while (true) {
        let field = '';
        if (text[i] === '"') {
          i++;
          while (true) {
            const j = text.indexOf('"', i);
            if (j < 0) fail('Guillemets non fermés.', 'Unclosed quote.');
            field += text.slice(i, j);
            i = j + 1;
            if (text[i] !== '"') break;
            field += '"';
            i++;
          }
          if (i < text.length && !',\r\n'.includes(text[i]))
            fail('Caractère après les guillemets.', 'Unexpected character after quote.');
        } else {
          const start = i;
          while (i < text.length && !',\r\n'.includes(text[i])) {
            if (text[i] === '"') fail('Guillemet isolé.', 'Stray quote.');
            i++;
          }
          field = text.slice(start, i);
        }
        if (++cells > 350002 || row.length >= 258 || result.length > 50000)
          fail('Tableau trop grand pour cette page.', 'This table exceeds the browser limits.');
        row.push(field);
        if (text[i] !== ',') break;
        i++;
      }
      if (text[i] === '\r') i++;
      if (text[i] === '\n') i++;
      result.push(row);
    }
    return result;
  }

  function decimal(value, row, col) {
    const m = /^([+-]?)(?:(\d+)(?:\.(\d*))?|\.(\d+))(?:[eE]([+-]?\d{1,3}))?$/.exec(value);
    if (!m || m[0] !== value || value.length > 90)
      fail('Nombre invalide, ligne ' + row + ', colonne ' + col + '.', 'Invalid number at record ' + row + ', column ' + col + '.');
    const fraction = m[3] || m[4] || '';
    const digits = (m[2] || '') + fraction;
    const places = fraction.length - Number(m[5] || 0);
    if (digits.replace(/^0+/,'').length > 60 || Math.abs(places)>60)
      fail('Précision ou échelle supérieure à 60.', 'Precision or scale exceeds 60.');
    return [BigInt((m[1] === '-' ? '-' : '') + digits), places];
  }

  function parse(text) {
    const [head, ...lines] = records(text);
    if (!head || !head.includes('task') || !lines.length)
      fail('En-tête attendu et au moins une ligne de données.', 'Expected a header and at least one data row.');
    const taskIndex = head.indexOf('task'), groupIndex = head.indexOf('group');
    const grouped = groupIndex >= 0;
    const indices = head.map((_, i) => i).filter(i => i !== taskIndex && i !== groupIndex);
    const names = indices.map(i=>head[i]);
    function valid(s) {
      return Boolean(s && s === s.trim() && Array.from(s).length <= 512 &&
        !/[\p{C}\p{Z}]/u.test(s.replace(/ /g,'')));
    }
    if (names.length < 2 || names.length > 256 || names.includes('group') ||
        !head.every(valid) || new Set(head).size !== head.length)
      fail('Il faut de 2 à 256 systèmes aux noms uniques. Les noms task et group sont réservés.',
           'Use 2 to 256 uniquely named systems. task and group are reserved.');
    if (lines.length * names.length > 250000)
      fail('Limite de 250 000 scores.', 'Limit of 250,000 scores.');
    const ids = new Set(), groups = new Set();
    let places = 0;
    const rows = lines.map((line, k) => {
      const id = line[taskIndex], group = grouped ? line[groupIndex] : 'all';
      if (line.length !== head.length || !valid(id) || !valid(group) || ids.has(id))
        fail('Ligne ' + (k+2) + ' incomplète, identifiant invalide ou répété.',
             'Record ' + (k+2) + ' is incomplete or has an invalid or duplicate ID.');
      ids.add(id);
      groups.add(group);
      const values = indices.map(j => {
        const value = decimal(line[j], k+2, j+1);
        places = Math.max(places, value[1]);
        return value;
      });
      return {id, group, values};
    });
    const scale = 10n ** BigInt(places);
    const totals = names.map(() => 0n);
    for (const row of rows) {
      row.values = row.values.map(([v, p], i) => {
        const x = v * 10n ** BigInt(places-p);
        totals[i] += x;
        return x;
      });
    }
    return {names, rows, grouped, groupCount:groups.size, scale, totals};
  }

  // Match the Python CLI's Unicode code point order for deterministic tie breaking.
  function byLabel(a, b) {
    if (a === b) return 0;
    if (!/[\uD800-\uDBFF]/.test(a+b)) return a < b ? -1 : 1;
    const x = Array.from(a), y = Array.from(b);
    for (let i=0; i<Math.min(x.length,y.length); i++) {
      const d = x[i].codePointAt(0)-y[i].codePointAt(0);
      if (d) return d;
    }
    return x.length-y.length;
  }

  function audit(data, direction = 'max', cap = null) {
    if (!['min','max'].includes(direction) ||
        (cap !== null && (!Number.isSafeInteger(cap) || cap < 0)))
      fail('Paramètres invalides.', 'Invalid settings.');
    const {names, rows, totals} = data;
    const sign = direction === 'max' ? 1n : -1n;
    const cmp = (a,b) => a > b ? -1 : a < b ? 1 : 0;
    const ranking = names.map((_,i) => i).sort((i,j) =>
      cmp(sign*totals[i],sign*totals[j]) || byLabel(names[i],names[j]));
    const leaders = ranking.filter(i => totals[i] === totals[ranking[0]]);
    if (leaders.length !== 1)
      return {direction, cap, ranking, leaders, minimum:null, comparisons:[]};
    const lead = leaders[0];
    const comparisons = ranking.slice(1).map(i => {
      const gap = (totals[lead] - totals[i]) * sign;
      const changes = [];
      for (let k = 0; k < rows.length; k++) {
        const v = rows[k].values;
        const gain = (v[lead] - v[i]) * sign;
        if (gain > 0n) changes.push({k, gain});
      }
      // A group quota keeps only its largest positive gains. The globally
      // largest remaining gains maximize the improvement for each prefix size.
      changes.sort((a,b) => cmp(a.gain, b.gain) || byLabel(rows[a.k].id, rows[b.k].id));
      const removed = [], usage = new Map();
      let improvement = 0n, leadAfter = totals[lead], otherAfter = totals[i];
      for (const {k, gain} of changes) {
        if (removed.length >= rows.length-1) break;
        const {group, values} = rows[k];
        const used = usage.get(group) || 0;
        if (cap !== null && used >= cap) continue;
        usage.set(group, used+1);
        removed.push(k);
        leadAfter -= values[lead];
        otherAfter -= values[i];
        improvement += gain;
        if (improvement > gap)
          return {i, gap, minimum:removed.length, removed, improvement, leadAfter, otherAfter};
      }
      return {i, gap, minimum:null, removed:[]};
    });
    const minimum = comparisons.reduce((best, c) => c.minimum !== null &&
      (best === null || c.minimum < best) ? c.minimum : best, null);
    return {direction, cap, ranking, leaders, minimum, comparisons};
  }

  return {parse, audit, maxBytes};
})();
if (typeof module === 'object' && module.exports) module.exports = BenchFlip;
