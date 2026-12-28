/* Six tasks, three groups of two, one common removal per group at most,
 * up to two removals in total. Only a strict overtake counts.
 *
 * The owner invents a fresh binary table and privately records a separate
 * recount of all 19 legal subsets. The reviewer enters three A,B totals.
 * Append yes or no in the order asked, keeping earlier answers unchanged.
 * Record the final verdict before the owner reveals the private recount.
 *
 * Practice with Node 22 from the repository root
 *   node review/blind_review.cjs 1,0 1,1 1,1
 *   node review/blind_review.cjs 1,0 1,1 1,1 no
 *   node review/blind_review.cjs 1,0 1,1 1,1 no yes
 *
 * Output is JSON. The packet field can be replayed by review/check.cjs.
 * Exit 0 means the request was valid. A result can still be undetermined.
 * Invalid inputs return exit 2. Use synthetic data only. Counts and
 * answers can reveal individual outcomes even without task identifiers.
 */
'use strict';

const {check} = require('./check.cjs');

function review(args) {
  if (!Array.isArray(args) || args.length < 3 || args.length > 5) {
    throw new Error('Expected three A,B pairs followed by at most two answers');
  }
  const groups = args.slice(0, 3).map((pair, i) => {
    if (typeof pair !== 'string' || !/^[0-2],[0-2]$/.test(pair)) {
      throw new Error('Each group needs two pass counts between 0 and 2, e.g. 1,0');
    }
    return {name: 'g' + (i + 1), rows: 2, passes: pair.split(',').map(Number)};
  });
  if (groups.reduce((gap, {passes: [a, b]}) => gap + a - b, 0) !== 1) {
    throw new Error('A must have exactly one more pass than B overall');
  }
  if (!groups.some(({passes: [a, b]}) => a === 1 && b === 1)) {
    throw new Error('At least one group must have counts 1,1');
  }
  const packet = {format: 'benchflip/1', budget: 2, systems: ['A', 'B'], groups, answers: []};
  let report = check(packet);
  for (const answer of args.slice(3)) {
    if (!report.question) throw new Error('Extra answer after a definite verdict');
    if (answer !== 'yes' && answer !== 'no') throw new Error('Use yes or no for each answer');
    packet.answers.push({...report.question, yes: answer === 'yes'});
    report = check(packet);
  }
  const question = report.question
    ? 'In ' + report.question.group + ', did A pass a task that B missed?'
    : null;
  return {status: report.status, question, packet};
}

module.exports = {review};

if (require.main === module) {
  try {
    console.log(JSON.stringify(review(process.argv.slice(2)), null, 2));
  } catch (error) {
    console.error(error.message);
    process.exitCode = 2;
  }
}
