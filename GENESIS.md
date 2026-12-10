# DRBT · GENESIS SEED CONTRACT

**ARTIFACT → TARGET → VISIBILITY → RECEIPT.**

## Objective

- Establish the drbt foundation through START Genesis without deploying, publishing, or modifying another product.
- Set Chronos’s private distribution package as the first implementation test and keep CleanHouse later.

## Inputs

- [DRBT.md](DRBT.md), [ROADMAP.md](ROADMAP.md), and the LIFE Technology MDBO specification.
- Installed START Genesis and the caller-bound SHA-256 of each of the three seed documents.
- The first private fixture is selected through an operator-approved handoff.
- The fixture is a private preparation bundle; the underlying plugin is not a public listing.

## MDBO v1 L1 taxonomy

Use the seven active roots from the MDBO specification with the identifiers and semantic forms in START's L1 contracts in `src/mdbo/l1/contracts.js`.

| Position | Root | Contract identifier | Form |
| --- | --- | --- | --- |
| 1 | Entities & Artifacts | `mdbo.l1.entities-artifacts` | `THING` |
| 2 | Structure & Relationships | `mdbo.l1.structure-relationships` | `RELATION` |
| 3 | Specification & Rules | `mdbo.l1.specification-rules` | `PRESCRIPTION` |
| 4 | Interfaces & Exchange | `mdbo.l1.interfaces-exchange` | `EXCHANGE` |
| 5 | Execution & Behavior | `mdbo.l1.execution-behavior` | `BEHAVIOR` |
| 6 | Condition & Integrity | `mdbo.l1.condition-integrity` | `CONDITION` |
| 7 | Lifecycle & Transitions | `mdbo.l1.lifecycle-transitions` | `TRANSITION` |
| 8 | Reserved | — | — |

The Chronos private preview asks whether a sealed package satisfies its declared identity, integrity, and private placement requirements. Its required semantic form is `CONDITION`. Artifact identity and placement rules supply context. The existing `VERIFY` realization remains `drbt.integrity.private-distribution-preview` under Condition & Integrity. The capability maps declare implemented lineages. This taxonomy declares the roots considered for classification.

## Execution contract

- START writes exactly the three seed documents from supplied creation instructions and independently checks their bytes.
- Identical reruns retain existing artifacts; a conflict must not overwrite different content.
- The first implementation test resolves a declared distribution capability and validates a read-only artifact, metadata, and visibility preview.
- Reject mismatched hashes, unsupported targets, or public visibility before any external effect.
- Preserve the canonical auth boundary and verify recovery and receipt behavior before claiming operational readiness.

## Definition of Done

- Retain the START command, Genesis report, named-file verification result, and all three digests.
- Keep the documents distinct: DRBT.md defines the product; ROADMAP.md sequences work; this contract sets Genesis acceptance.
- This document-only pass does not establish a running wizard, provider integration, or release authority.
