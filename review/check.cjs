/* Independent reviewer for one-ticket/1. The only input is the public report.
 * The embedded checker uses no network, DOM, storage or model runtime.
 */
const Verdict = (() => {
  'use strict';

  function requireThat(condition, message) {
    if (!condition) throw new Error(message);
  }

  function record(value, fields, label) {
    requireThat(value !== null && typeof value === 'object' && !Array.isArray(value) &&
      Reflect.ownKeys(value).length === fields.length &&
      fields.every(key => Object.prototype.hasOwnProperty.call(value, key)),
      'Invalid fields for ' + label);
  }

  function integer(value, low, high, label) {
    requireThat(Number.isSafeInteger(value) && value >= low && value <= high,
      'Invalid integer for ' + label);
  }

  function name(value, label) {
    requireThat(typeof value === 'string' && value.length > 0 && value.length <= 320 &&
      value === value.trim() && Array.from(value).length <= 160 &&
      !/[\p{C}\p{Z}]/u.test(value.replace(/ /g, '')),
      'Invalid name for ' + label);
  }

  // Native parsing validates JSON syntax. Reject repeated object members, including
  // escaped aliases, before accepting a report on a last-value-wins platform.
  function parse(text) {
    requireThat(typeof text === 'string', 'Expected JSON text');
    const value = JSON.parse(text);
    const stack = [];
    // Every numeric field is an integer. A decimal such as 1.00000000000000001
    // rounds to 1 in JavaScript, so reject noninteger tokens before inspecting values.
    for (const token of text.matchAll(/"(?:[^"\\]|\\.)*"(\s*:)?|[{}]|(-?[0-9][0-9eE.+-]*)/g)) {
      if (token[2] && /[eE.]/.test(token[2])) throw new Error('Expected integer tokens');
      if (token[0] === '{') stack.push(new Set());
      else if (token[0] === '}') stack.pop();
      else if (token[1]) {
        const key = JSON.parse(token[0].slice(0, -token[1].length));
        const seen = stack[stack.length - 1];
        requireThat(!seen.has(key), 'Duplicate JSON field');
        seen.add(key);
      }
    }
    return value;
  }

  function check(packet) {
    record(packet, ['format', 'budget', 'systems', 'groups', 'answers'], 'report');
    requireThat(packet.format === 'one-ticket/1', 'Unknown report format');
    const {budget, systems, groups, answers} = packet;
    requireThat(Array.isArray(systems) && systems.length >= 2 && systems.length <= 256,
      'Expected 2 to 256 systems');
    requireThat(Array.isArray(groups) && groups.length >= 1 && groups.length <= 5000,
      'Expected 1 to 5000 groups');
    requireThat(systems.length * groups.length <= 500000, 'Too many score cells');
    requireThat(Array.isArray(answers) && answers.length <= groups.length * (systems.length - 1),
      'Invalid answer list');

    const bySystem = new Map(), byGroup = new Map();
    const totals = Array(systems.length).fill(0);
    let rows = 0;
    for (const system of systems) {
      name(system, 'system');
      requireThat(!bySystem.has(system), 'Duplicate system');
      bySystem.set(system, bySystem.size);
    }
    for (const g of groups) {
      record(g, ['name', 'rows', 'passes'], 'group');
      name(g.name, 'group');
      requireThat(!byGroup.has(g.name), 'Duplicate group');
      byGroup.set(g.name, byGroup.size);
      integer(g.rows, 1, 1000000000 - rows, 'group size');
      rows += g.rows;
      requireThat(Array.isArray(g.passes) && g.passes.length === systems.length,
        'Wrong pass-count width');
      for (let j = 0; j < systems.length; j++) {
        integer(g.passes[j], 0, g.rows, 'pass count');
        totals[j] += g.passes[j];
      }
    }
    integer(budget, 0, rows - 1, 'budget');
    const order = Array.from(bySystem.values()).sort((i, j) =>
      totals[j] - totals[i] || i - j);
    const first = order[0];
    requireThat(totals[first] > totals[order[1]], 'Baseline leader must be unique');

    // 0 = unknown, 1 = confirmed absent, 2 = confirmed present. Index by
    // integer pairs so arbitrary system and group names cannot collide.
    const claims = new Uint8Array(systems.length * groups.length);
    for (const item of answers) {
      record(item, ['group', 'rival', 'yes'], 'answer');
      const i = byGroup.get(item.group), j = bySystem.get(item.rival);
      requireThat(i !== undefined && j !== undefined && j !== first, 'Unknown group or rival');
      requireThat(typeof item.yes === 'boolean', 'Answer must be boolean');
      const g = groups[i], a = g.passes[first], b = g.passes[j];
      requireThat(a > 0 && a <= b && b < g.rows, 'Answer must concern an unresolved cell');
      const slot = j * groups.length + i;
      requireThat(claims[slot] === 0, 'Duplicate answer');
      claims[slot] = item.yes ? 2 : 1;
    }

    const rivals = [];
    let question = null, status = 'stable';
    for (const j of order.slice(1)) {
      const margin = totals[first] - totals[j];
      const threshold = margin + 1;
      const guaranteed = [], possible = [];
      let ask = null;
      for (let i = 0; i < groups.length; i++) {
        const g = groups[i], a = g.passes[first], b = g.passes[j];
        const response = claims[j * groups.length + i];
        // If A has more successes than B, at least one A-only pass exists.
        // Otherwise one is possible exactly when A passes and B fails somewhere.
        if (a > b || response === 2) {
          guaranteed.push(g.name);
          possible.push(g.name);
        } else if (a > 0 && b < g.rows && response === 0) {
          possible.push(g.name);
          if (ask === null || g.rows > ask.rows) ask = g;
        }
      }
      const lower = guaranteed.length, upper = possible.length;
      let state = 'stable';
      if (budget >= threshold && upper >= threshold) {
        if (lower >= threshold) {
          state = status = 'vulnerable';
        } else {
          state = 'undetermined';
          if (status === 'stable') {
            status = state;
            question = {group: ask.name, rival: systems[j]};
          }
        }
      }
      rivals.push({name: systems[j], margin, threshold, lower, upper, status: state,
        guaranteed, possible});
    }
    if (status !== 'undetermined') question = null;
    return {status, leader: systems[first], rows, groups: groups.length,
      rivals, question, answers: answers.length};
  }

  return {check, parse};
})();

if (typeof module !== 'undefined' && module.exports) {
  module.exports = Verdict;
  if (require.main === module) {
    try {
      if (process.argv.length > 3) throw new Error('Usage: node check.cjs [report.json|-]');
      const path = process.argv[2];
      const bytes = require('node:fs').readFileSync(path && path !== '-' ? path : 0);
      const report = Verdict.parse(new TextDecoder('utf-8', {fatal:true}).decode(bytes));
      process.stdout.write(JSON.stringify(Verdict.check(report), null, 2) + '\n');
    } catch (error) {
      process.stderr.write('Invalid report: ' + error.message + '\n');
      process.exitCode = 2;
    }
  }
}
