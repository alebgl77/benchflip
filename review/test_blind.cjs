'use strict';

const assert = require('node:assert/strict');
const {review} = require('./blind_review.cjs');
const {check} = require('./check.cjs');

const sum = xs => xs.reduce((a, b) => a + b, 0);
const indices = [0, 1, 2, 3, 4, 5];
const groups = [[0, 1], [2, 3], [4, 5]];
const drops = [[], ...indices.map(i => [i])];
for (const i of indices) {
  for (const j of indices) {
    if (i < j && Math.floor(i / 2) !== Math.floor(j / 2)) drops.push([i, j]);
  }
}
assert.equal(drops.length, 19);

let stable = 0, vulnerable = 0, steps = 0;
for (let mask = 0; mask < 4096; mask++) {
  const a = indices.map(i => (mask >> i) & 1);
  const b = indices.map(i => (mask >> (i + 6)) & 1);
  const counts = groups.map(([i, j]) => [a[i] + a[j], b[i] + b[j]].join(','));
  if (sum(a) !== sum(b) + 1 || !counts.includes('1,1')) {
    assert.throws(() => review(counts));
    continue;
  }

  // Recount every retained roster before giving the reviewer any answers.
  const margins = drops.map(removed =>
    sum(indices.filter(i => !removed.includes(i)).map(i => a[i] - b[i])));
  const expected = Math.min(...margins) < 0 ? 'vulnerable' : 'stable';
  const args = counts.slice();
  let result = review(args);
  assert.equal(result.status, 'undetermined');
  while (result.question) {
    assert.ok(args.length < 5);
    const question = check(result.packet).question;
    const g = Number(question.group.slice(1)) - 1;
    assert.equal(result.question, 'In g' + (g + 1) + ', did A pass a task that B missed?');
    args.push(groups[g].some(i => a[i] > b[i]) ? 'yes' : 'no');
    result = review(args);
    steps++;
  }
  assert.equal(result.status, expected);
  assert.equal(check(result.packet).status, expected);
  assert.equal(result.packet.answers.length, args.length - 3);
  assert.throws(() => review([...args, 'yes']));
  if (expected === 'stable') stable++;
  else vulnerable++;
}
assert.deepEqual([stable, vulnerable, steps], [192, 288, 576]);

for (const malformed of [null, [], ['1,0', '1,1'], ['3,0', '1,1', '0,2'],
  ['1,0', '1,1', '1,1', 'maybe'], ['1,0', '1,1', '1,1', 'no', 'no', 'yes'],
  ['1,0', '1,1', '1,1', 'yes', 'yes'], ['1,0', '1,1', 11]]) {
  assert.throws(() => review(malformed));
}
console.log('Blind challenge: 480 eligible tables, 9,120 recounts, 3,616 ineligible tables rejected.');
