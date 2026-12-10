import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { UNIVERSAL_L1_CONTRACTS, evaluateApplicability } from '../../../start/src/mdbo/l1/contracts.js';
import { evaluateL1Candidates } from '../../../start/src/mdbo/engine.js';
import { createResolutionContext } from '../../../start/src/mdbo/context.js';

const evidence = JSON.parse(readFileSync(0, 'utf8'));
const obligation = {
  operator: evidence.operator,
  requirements: [
    { form: 'CONDITION', predicate: 'INTEGRITY', requirement_role: 'REQUIRED', resolution_state: 'ESTABLISHED' },
    { form: 'THING', predicate: 'IDENTITY', requirement_role: 'CONTEXT', resolution_state: 'ESTABLISHED' },
    { form: 'PRESCRIPTION', predicate: 'CONSTRAINT', requirement_role: 'CONTEXT', resolution_state: 'ESTABLISHED' },
  ],
};
const candidates = UNIVERSAL_L1_CONTRACTS.map((contract) => ({
  capability_id: contract.capability_id,
  evaluate: (context) => evaluateApplicability(contract, context.obligation, context),
}));
const context = createResolutionContext({ operator: evidence.operator, obligation, evidence });
const result = evaluateL1Candidates({ candidates, context, schedule: 'forward' });
const reverse = evaluateL1Candidates({ candidates, context, schedule: 'reverse' });
assert.deepEqual(result.l1_results, reverse.l1_results);
assert.equal(result.status, 'SELECTED');
assert.equal(result.selected_l1, evidence.existing_l1);
assert.equal(result.l1_results.length, 7);
console.log(JSON.stringify({
  selected_l1: result.selected_l1,
  roots: result.l1_results,
}));
