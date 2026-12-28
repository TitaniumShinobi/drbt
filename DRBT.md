// 11/30/2026 drbt Canonical Library

# YOU ARE HERE

**This is the drbt Master Rubric.** It defines drbt's identity, anatomy, presentation, interaction, distribution behavior, operational boundaries, and continuity.

drbt is LIFE Technology's distribution and SEO Wizard. It resolves the product, artifact, destination, audience, and authority; performs the supported operation; verifies the actual consumer route; and preserves the result.

Governing architecture: the LIFE Technology MDBO specification. This rubric defines how drbt applies that architecture to distribution, reachability, and discoverability.

```text
Product or creative work
          ↓
Artifact + destination + audience + authority
          ↓
Prepare → Preview → Execute → Verify
          ↓
Consumer access + observable product result
          ↓
Durable receipt + supported recovery
```

The existing agent host supplies the composer, editor, and native control surfaces. Product websites, listings, downloads, and application entry points carry the public experience.

The layouts and workflows below define intended product behavior. Support is established separately for each capability, host, provider, and operation through its observed execution evidence.

---


## Shared architectural defaults — December 11, 2026

**Register once. Resolve once. Use everywhere.**

The Registered Knowledge Graph is the Canonical Reference Library framework across LIFE Technology products. Resolve existing registered references, capabilities and Realizations before new discovery or generation. Preserve provenance, identity, applicability and verification; registration does not confer execution authority. Revalidate changed or invalidated references. Adopt progressively at each product's roadmap milestone; reuse existing mechanisms rather than create parallel systems.

### VALORIE (VAL-001) — Internal deterministic evidence steward

Evidence is the authority. Valorie is the steward. VALORIE operates without an LLM within MDBO Condition & Integrity, composing with Lifecycle & Transitions. Recover and adapt GRID's existing implementation and integration contract (`scripts/health/`, `docs/VALORIE_INTEGRATION.md`).

- Bind evidence to the exact task, target, attempt, context and authorization.
- Validate producer records and sealed cases before admitting findings.
- Resolve obligations as ESTABLISHED, REFUTED, INDETERMINATE, EXHAUSTED or BLOCKED; preserve contradictions and unresolved obligations.
- Persist determinations and accountable handoffs; delivery remains pending until explicit receiver acknowledgment.
- Recover retained results after interruption without automatically repeating operations. A collector's success does not establish a repair or publication; unrelated failures do not erase established findings.
- VALORIE neither grants execution authority nor replaces MIBO independent audit. Persistence does not itself wake another worker or prove VVAULT delivery.

### drbt application

Evaluate each distribution, discoverability and orchestration obligation independently against admitted evidence. Preserve verified destination results while retaining outstanding obligations. Do not equate provider access, upload acknowledgment or refusal with verified publication. VALORIE integration is pending independent qualification; retain bare drbt operation without mandatory auth or VVAULT runtime dependency.

# Commands

## Native Invocation

Use the native terminal entry point from the verified drbt runtime root. The examples use macOS system Python. Run the following commands from that root.

```sh
DRBT_ROOT="$(pwd -P)"
drbt() { /usr/bin/python3 -IB "$DRBT_ROOT/tools/scripts/drbt" "$@"; }
drbt task --help
drbt release --help
drbt release publish --help
drbt prepare-index --help
drbt verify-private --help
/usr/bin/shasum -a 256 "$DRBT_ROOT/tools/scripts/drbt" "$DRBT_ROOT/core/src/selfgrow.py"
```

Record the root and compare the hashes with the accepted runtime, offer context or host pins for the task. The CLI has no standalone runtime-identity or persistent job-status command. Read the exit status and JSON from the invocation. Verify the operation's receipt and effect counts before reporting completion. For selfGrow, inspect the returned offer, pending prerequisites, registration status or receipt path. An offer response can exit 2 while awaiting inputs or approval.

The live CLI accepts named commands with flags, mapped selfGrow task keys, and structured files. It has no ordinary free-text request input. The VS Code adapter below also has no chat or Composer request receiver. This is a product deficiency for natural-language operation. Where an eligible structured interface exists, carry the user's original scope and acceptance criteria into its inputs. A request that has no supported interface remains pending product repair.

| Task | Invocation and result |
| --- | --- |
| Plan a release | `drbt release plan --request "$PLAN_REQUEST" --state-dir "$STATE_DIR" --output "$PLAN_JSON"`. Reads the existing structured request and writes the plan to the explicit output path. Inspect stdout and the plan JSON for authorization and effect counts. |
| Verify a private package | `drbt verify-private --artifact "$ARTIFACT" --name "$NAME" --version "$VERSION" --target local-evaluation --visibility private`. Requires an operator-provisioned private approval. The public copy ships without that approval. |
| Prepare an index preview | `drbt prepare-index --manifest "$INDEX_MANIFEST" --output-dir "$INDEX_OUTPUT"`. Requires an operator-provisioned, admitted index preview policy. The public copy ships without that approval. |
| Inspect Marketplace admission | `drbt release publish --channel vs-marketplace --visibility public --release-request "$RELEASE_REQUEST" --artifact "$VSIX" --receipt-dir "$RECEIPTS" --dry-preflight`. Use the exact admitted request and artifact and an existing owner-only directory outside the runtime. Dry preflight checks local admission. Use `--connected-readiness` in place of `--dry-preflight` to verify live publisher write authority and destination without a claim or upload. Use `--reconcile-only` for permitted readback of an uncertain or existing submission. Read the returned JSON and `command_receipt` when present. |
| Resolve VSIX inventory | `drbt task vsix-inventory --artifact "$VSIX" --artifact-sha256 "$VSIX_SHA256"`. Inspect the returned offer or registered realization result. |
| Resolve the Marketplace selfGrow task | Use the exact task command below. The signed Marketplace admission and the scoped selfGrow offer have separate approval controls. |

```sh
drbt task vs-marketplace-publish --artifact "$VSIX" --artifact-sha256 "$VSIX_SHA256"   --release-request "$RELEASE_REQUEST" --release-request-sha256 "$REQUEST_SHA256"
```

Read `offer_path`, `offer_sha256`, `approval_eligible`, `pending` and `expires_at` from an issued offer. An owner signs the exact saved bytes only when the offer is eligible and current.

```sh
/usr/bin/ssh-keygen -Y sign -n drbt-selfgrow-v1 -f "$OWNER_PRIVATE_KEY" "$OFFER_PATH"
```

Resume the same task with the same inputs plus `--offer-sha256 "$OFFER_SHA256" --approval "$OFFER_PATH.sig"`. For a saved Marketplace offer, the same task also supports `--wait-for-offer-sha256 "$OFFER_SHA256"` to wait for its detached signature and resume the authorized operation. Use the waiting mode only when execution on arrival is authorized. Retrieve offers and selfGrow receipts under `evidence/selfgrow/` using the paths returned by drbt. Verify reuse from the separate invocation's receipt and provider effect counts.

### Maintainer release workflows

LIFE Technology qualified a terminal receiver for synchronized GitHub and Microsoft Marketplace distribution against local fixtures. The native fixture harness, historical signed state and local Git source preparation command are provisioned on the maintainer host. The public source copy omits those local tools and records. An installed extension contributes the release-planning and verification commands below.

### Prepare an Open VSX package

Set `VERSION`, `VSIX` and `VSIX_SHA256` to the reviewed version, absolute package path and SHA-256 digest. Use an existing owner-only `RECEIPTS` directory outside the drbt installation.

```sh
/usr/bin/python3 -IB "$DRBT_ROOT/tools/scripts/drbt-openvsx" prepare \
  --namespace life-tech --extension drbt --version "$VERSION" \
  --artifact "$VSIX" --artifact-sha256 "$VSIX_SHA256" --receipt-dir "$RECEIPTS"
```

Read `receipt_path` from the result. The receipt binds the exact VSIX and its listing metadata. It records publisher connection as `NOT_VERIFIED` and publication authorization as false.

## Composer

The verified adapter source is the VS Code extension `life-tech.drbt`. It contributes Command Palette actions in a trusted workspace and dispatches to a local canonical runtime. No ordinary Composer message or chat participant is implemented by this adapter.

1. In VS Code 1.100 or later, install the approved VSIX using **Extensions: Install from VSIX...**. Confirm that **Extensions** identifies the installed package as `life-tech.drbt` at the approved version.
2. In **User Settings (JSON)** set `drbt.runtimeRoot` to the absolute canonical runtime path and optionally `drbt.pythonPath` to the approved Python 3.9+ interpreter. The adapter reads user settings and defaults to `python3`.
3. Before dispatch, the adapter compares the selected root against every digest in its packaged `src/runtime-sha256.json`. A digest mismatch stops dispatch. Use the extension and its verified public runtime from the same release.
4. Open the Command Palette and select the applicable drbt action.

   - **drbt: Plan Release** selects a request JSON, a state folder and a plan output path.
   - **drbt: Verify Private Package** selects the package and prompts for name and version.
   - **drbt: Prepare Product Index Page** selects an index manifest and output folder.
   - **drbt: Check Marketplace Publish (dry preflight)** selects the immutable request JSON, the exact VSIX and an external private receipt folder.
   - **drbt: Publish Extension to Marketplace** selects the same three inputs and dispatches the admitted release route. Use it only for a separately authorized publication through that route. The Command Palette action does not expose the selfGrow task or connected-readiness flags.

5. Open **View → Output** and select **drbt** to see native stdout, stderr and exit status. Follow the plan output or receipt path in the returned JSON. Use the terminal interface for selfGrow offers and approval status.

Use the canonical Wizard Invocation and Supervision section of the LIFE Technology MDBO specification to supervise these interfaces.

**Discover → Plan → Approve → Verify → Receipt.**

Execution occurs between authorization and verification. Preparation should make the proposed operation concrete before the operator needs to decide.

```text
Request in the existing agent composer
        ↓
Discover product + current distribution state
        ↓
Resolve destination and supported capability
        ↓
Prepare artifact, metadata, instructions, and preview
        ↓
Review scoped operation
        ├── Modify → Revise preview
        ├── Reject → Preserve draft; no external effect
        └── Approve / existing authority applies
                  ↓
                Execute approved operation
                  ↓
                Verify the destination and user route
                  ↓
                Receipt in the same conversation
```

**Command vocabulary**

These are intended user operations. Exact command-palette labels, CLI names, and MCP tools belong to verified host adapters.

| Operation | What the user receives |
| --- | --- |
| Discover product | Resolved product identity, source revision, configured tools and workflows, existing releases, available routes, and separately recorded functional acceptance. |
| Manage destinations and connections | Discover or add a destination; inspect, update, reuse, or disconnect its named connection while preserving release history. |
| Prepare distribution | Artifact inventory, metadata, download or access instructions, and scoped release preview. |
| Preview website or listing | The proposed public presentation and the destination of each primary action. |
| Inspect reachability | Evidence for DNS, HTTPS, the served product, and its download or launch route. |
| Inspect discoverability | Search metadata, indexing eligibility, listing visibility, and observed discovery results. |
| Publish or deploy | Execution of the specific release already authorized by the operator. |
| Verify installation or first use | A fresh consumer route through the supported host, store, browser, or media service. |
| Inspect distribution history | The request, revisions, attempts, destination responses, receipts, and recovery history. |
| Resume or recover | Reconciliation of interrupted work followed by the next eligible action. |
| Withdraw, replace, or restore | A preview of the supported change to an existing release and its consequences. |

Unavailable capabilities stay out of the executable command list. The Distribution Library can explain a planned destination without presenting a working Publish button.

For an already-live product, discover its existing destination and release history first. The operation may be verification, repair coordination, an update, or release replacement. Reconcile that existing product record before proposing first publication.

One approved operation continues through its ordinary preparation, execution, verification, and bounded recovery. Request another decision only when the intended effect or authority materially changes.

**Deployment trigger policy**

Deployment automation begins at an authorized release decision. Each product defines its eligible trigger: explicit dispatch, promotion to a designated deployment branch, or another supported release event. Ordinary edits and development-branch pushes remain development activity.

```text
Develop and verify changes
          ↓
Select the intended release revision
          ↓
Authorized production promotion / explicit deployment request
          ↓
Existing registered deployment route
          ↓
Verify deployed revision + readiness + consumer route
          ↓
One result and receipt
```

For a deployment-branch workflow, a push or merge into the configured branch is a deployment effect. Resolve the current trigger policy before use, and observe an existing run when the authorized promotion has already started the operation.

---

# Core

**LOW PROCESSING SOFTWARE**

**DISTRIBUTION. DISCOVERABILITY.**

**ARTIFACT → TARGET → VISIBILITY → RECEIPT.**

drbt is LIFE Technology's distribution and SEO Wizard. It takes an identified product or creative work, prepares its route to the intended audience, performs authorized distribution, and establishes whether people can actually reach and use the intended release.

Its work spans product websites, domains, hosting, repositories, extension registries, app stores, game storefronts, digital-asset catalogs, music services, and media distribution networks.

Each product retains its own identity, artifact, supported platforms, and acceptance requirements. drbt resolves these from the product contract. Existing live products remain in scope throughout updates, repair coordination, and release replacement.

**Tangible outcome:** A person discovers the product, reaches the correct page or listing, obtains the appropriate release, and completes its first meaningful use. The operator can inspect what drbt changed and what was verified.

## AI Messenger Distribution Contract (LAW)

**Every AI messenger app that features plugins SHALL have drbt.**

- drbt SHALL pursue public distribution through each AI messenger's supported plugin, app, connector, or extension admission interface, including the platform's ordinary mobile, web, and desktop consumer surfaces where that interface is offered. The Distribution Library SHALL track existing and emerging eligible hosts; the initial lineup is Antigravity, Claude, ChatGPT, Grok, and Visual Studio Code, not an exhaustive list.
- Each host integration SHALL use the same product-owned drbt engine and MDBO capability chain through an appropriate native adapter. An interface adapter is not a substitute engine. Obtain required provider approval, publisher authority, and user consent through supported channels; do not bypass platform restrictions.
- For each eligible host and consumer surface, establish public discovery by the intended audience, installation or activation from the normal interface on the free tier using an independent account, onboarding without developer-only setup, an ordinary-language distribution request, native execution of an authorized operation, and a verifiable result and durable receipt. A local/private host test, signed-in owner preview, MCP handshake, submission acknowledgment, or marketplace listing on another platform SHALL NOT substitute for this proof.
- Keep per-host release, discoverability, use, and recovery evidence distinct. If a provider does not yet expose a supported public route or approval is pending, record the precise limitation, retain the original task, and pursue the supported route when available. Do not mark that host publicly accepted or declare universal coverage on partial evidence. Public host adoption is a continuing distribution obligation, distinct from exhaustive support for every downstream publishing destination.

**Complement existing tools**

drbt complements the tools already used to prepare, deploy, release, publish, distribute, and promote a product. Build systems, hosting platforms, registries, publishing services, and SEO tools retain their own responsibilities. drbt connects their supported operations into one authorized distribution workflow and verifies the result the intended audience receives.

Existing projects, configured workflows, named connections, and provider records are the starting point. Use supported APIs, CLIs, MCP interfaces, or host adapters through eligible MDBO capabilities. An operation can coordinate one tool, combine several, or use a native drbt capability as appropriate.

```text
Product distribution objective
              ↓
Resolve existing tools + configuration + authority
              ↓
Coordinate their supported operations
              ↓
Correlate artifacts and provider operation references
              ↓
Verify the intended consumer result
              ↓
One request history + receipt + recovery state
```

Provider consoles and established workflows remain usable independently. Reconcile their actual state before the next operation, including changes made outside drbt. Establish compatibility per tool, operation, account scope, and adapter through verified execution.

**Product anatomy**

```text
                         drbt
                           │
          ┌────────────────┼────────────────┐
          │                │                │
      PREPARATION       DISTRIBUTION      DISCOVERY
          │                │                │
      Product identity  Website / host    Product index
      Artifact          Store / registry  Search metadata
      Release metadata  Media distributor Catalog presence
      Instructions      Release channel   Visitor route
          │                │                │
          └────────────────┼────────────────┘
                           ↓
                  Verify actual experience
                           ↓
                  Receipt + recovery state
```

**Wizard responsibilities**

| System | Responsibility in this product relationship |
| --- | --- |
| START | Establish operational existence, startup, and runtime health at its boundary. |
| auth | Establish identity, authorized access, and applicable account or device permissions. |
| drbt | Prepare and operate distribution, reachability, and discoverability. |
| AUTO / MDBO | Provide governed deterministic resolution and continuing orchestration through eligible capabilities. |
| chronos | Schedule an authorized release or follow-up when temporal orchestration is required. |
| VVAULT | Preserve authorized account history and receipts through a verified persistence contract. |
| Existing tools and services | Execute their supported build, deployment, publishing, distribution, or analysis operations and expose their operation references and results. |
| Product runtime | Deliver the product's own functionality after access or installation. |

```text
AUTO / MDBO governs applicable operations throughout

START                   auth                    drbt
Operational existence → Authorized access → Distribution
                                                ↓
                                    Product reaches its audience
                                                ↓
                                    AUTO / governed next operation
                                                ↓
                                    Continuing product workflow
```

These responsibilities define the integration boundaries. Reuse established access and invoke each dependency where the selected operation requires it. AUTO's orchestration can participate wherever an eligible capability applies.

**Distribution object**

A release is resolved against one coherent product record. This is conceptual anatomy, not a new mandatory serialized schema.

```text
Product
├── Canonical name + publisher / owner
├── Product contract + distribution requirements
├── Source revision
├── Artifact or hosted release
│   ├── Version + digest or immutable deployment reference
│   ├── OS / architecture / supported host, where applicable
│   └── Product license + release terms
├── Destination
│   ├── Provider + account + app / package / catalog identity
│   ├── Channel / branch / track
│   └── Visibility + territory + release timing
├── Presentation
│   ├── Product index + listing metadata + approved assets
│   └── Download / install / open / play instructions
└── Distribution history
    ├── Approved operation + provider operation reference
    ├── Observed outcome + first-use evidence
    └── Receipt + supported recovery
```

The same marketing name can exist on several platforms. Each platform keeps its actual identifiers. drbt records the mapping instead of assuming that similar spelling establishes common ownership or compatibility.

**Complete deployment unit**

For a hosted product, the release includes every applicable component needed to serve that revision coherently:

```text
Intended application release
├── Source / build revision
├── Frontend build and published static assets
├── Backend code and dependency requirements
├── Runtime configuration and service contract
├── Database and object-storage compatibility contracts
└── Verification and recovery scope for those components
```

Frontend assets, backend code, runtime configuration, and applicable data/storage contracts must represent one coherent release. drbt resolves the full deployment unit, uses the existing supported pipeline, and verifies the release that users actually receive. Configuration references named connections and secrets held by auth or the host. Required database migrations, storage changes, and their recovery behavior are identified and scoped explicitly; production data remains governed by its own contract.

Existing CI, deployment controllers, product scripts, and service managers are reusable implementation surfaces. drbt discovers their contracts and coordinates eligible capabilities around them. Versioned product configuration supplies the target-specific detail while a shared controller owns dispatch.

**Distribution surfaces**

| Surface | What drbt prepares and verifies |
| --- | --- |
| App Store | Approved application record, build, presentation, test distribution, review, and intended release. |
| cloudflared / DNS | The approved hostname, authoritative records, tunnel route, connector, and intended origin. |
| DigitalOcean / SSH | The approved server identity, authorized remote access, staged release, and public result. |
| GoDaddy / HTTP | The domain's actual public response, expected redirects, product identity, and visitor route. |
| Play Store | Approved application record, bundle, test track, listing, and production release. |
| SEO | Accurate discoverable product content, indexing eligibility, and separately observed search presence. |
| Steamworks | Approved game record, store presentation, build, private test branch, and consumer release. |
| Repositories and downloads | Exact release assets, versioned instructions, integrity evidence, and supported access. |
| Music, video, and assets | Correct work, rights-holder identity, distributor route, destination metadata, and availability. |

These are product responsibilities. The provider's name alone does not establish an operational adapter.

**End-to-end distribution**

```text
Product release intent
        ↓
Resolve product + artifact + audience
        ↓
Discover existing destination state
        ↓
Eligible capability and target?
        ├── No → Explain the unresolved requirement
        └── Yes
              ↓
            Prepare presentation + access route
              ↓
            Preview exact operation
              ↓
            Apply established release authority
              ↓
            Upload / deploy / submit / publish
              ↓
            Observe provider processing
              ↓
            Verify public or private consumer route
              ↓
            Receipt + next eligible operation
```

**Different outcomes remain visible**

| Outcome | What has actually been established |
| --- | --- |
| Prepared | Local artifact, metadata, and instructions exist. |
| Submitted | The destination acknowledges a particular submission. |
| In review / processing | The provider has not yet completed its part. |
| Published | The listing or release is exposed to its intended audience at the destination. |
| Reachable | The expected address or access route responds; product behavior is assessed separately. |
| Discoverable | The intended listing or search route was observed. |
| Installed / accessible | The selected audience can obtain or open the intended release. |
| First use verified | The specifically named first-use action worked for the recorded release and environment. |
| Product workflow accepted | The relevant scenario from the product's own rubric passed, with its scope and evidence recorded. |

These outcomes are related observations, not one universal linear state machine. A private install can work before any public listing exists. A public listing can appear before the build is usable. drbt records each observation independently.

A product can be live and reachable while required functionality remains incomplete or fails. Preserve both facts. Passing a greeting, launch, readiness endpoint, or isolated operation does not close unrelated product requirements. Track the evidence source and observation date alongside each result.

**Already-live products**

```text
Existing live product
        ↓
Resolve deployed identity + consumer route + known problems
        ↓
Evaluate the requested product workflow
        ├── Pass → Record the specific accepted behavior
        └── Incomplete / failed
                  ↓
                Preserve live status and failure evidence
                  ↓
                Resolve responsible product capability or development work
                  ↓
                Authorized repair / release update
                  ↓
                Verify delivery and the previously failing workflow
                  ↓
                Receipt with separate distribution and functionality results
```

drbt owns distribution and its verification, and coordinates the appropriate product work when functional failure blocks the intended outcome. Preserve existing account and release identities while resolving the failed behavior. The next operation follows the actual deployed state and the authorized change.

**Low processing operation**

Deterministic inspection, identity matching, metadata validation, supported dispatch, and receipt reconciliation should run without repeatedly consulting a model. AI can help interpret intent or prepare presentation when requested; that work remains distinguishable from the native distribution runtime.

Cache stable provider definitions with provenance, invalidate observations when relevant inputs change, and use bounded event observation or polling. A control panel does not need to remain visible for a supported native operation to continue.

---

# CSS Rubric

> *One recognizable product identity from discovery to first use. Native host controls for distribution management. Minimal visual overhead.*

This section defines presentation. GUIX defines what the user does and how each interaction changes state.

- Preserve each product's identity across its website, marketplace listing, installation guidance, and host presence. drbt's own website and plugin follow the same rule.
- Use the product's approved glyph, name, typography, imagery, terminology, and actual license or pricing metadata. Do not borrow another Wizard's license or invent brand assets.
- Let the distributed product remain the primary subject of its own page. drbt supplies the distribution workflow.
- Use the host's native controls, typography, spacing, themes, focus behavior, and status presentation inside agent coders.
- Dedicated drbt surfaces inside hosts are limited to control panels, diagnostics, and settings. The existing composer and editor carry the conversational and document workflows.
- Maintain responsive website composition across desktop, tablet, and phone. Reflow comparison and download rows while preserving explicit platform selection.
- Support keyboard use, readable contrast, text scaling, visible focus, descriptive labels, and status that does not depend on color.
- Keep public product information available without unnecessary script execution. Use motion and dependencies only where they improve a concrete interaction.
- Product design congruence belongs to Luna and Xiomara; showcase and instructions follow the assigned product collaborators, with independent usability verification.

**Shared product index**

One canonical index represents one product. Platform choices change the available release route within that identity.

```text
┌─────────────────────────────────────────────────────────────┐
│ [Product glyph] Product        Documentation    Support     │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│                       PRODUCT NAME                          │
│                 What it helps the visitor do                │
│                                                             │
│               [Approved product image / demo]               │
│                                                             │
│ Platform: [ Detected supported platform ▼ ]                 │
│           Choose another platform                           │
│                                                             │
│                [ Download / Install / Open ]                │
│                Version • channel • availability             │
│                                                             │
├─────────────────────────────────────────────────────────────┤
│ Practical uses        Supported environments                │
│ Getting started       Release notes and requirements        │
├─────────────────────────────────────────────────────────────┤
│ LIFE Technology       Product license       Privacy / Help  │
└─────────────────────────────────────────────────────────────┘
```

The diagram describes hierarchy, not a new fixed pixel grid. Preserve the product's approved design system. A cloud application uses **Open**; a native build uses an appropriate **Download** or store action; a host extension uses **Install in host**.

**Congruence across surfaces**

```text
Approved product identity
       ├── Canonical product index
       ├── Search / social preview
       ├── Store or registry listing
       ├── Download and setup instructions
       └── Installed host presence / product first use
```

**State presentation**

Show audience, release state, and evidence separately:

```text
Audience:       Private / Test / Unlisted / Public
Release:        Draft / Prepared / Processing / Published
Observation:    Verified / Pending / Failed / Uncertain
Functionality:  Named product scenario + result + evidence source
```

These are human-readable concepts, not prescribed enum names. Use the destination's actual audience controls and native host styling. A private preview must never resemble an available public download. Preview artwork or search snippets remain clearly labeled until observed in their destination.

---

# VVAULT Handshake

This section defines drbt's receipt-persistence and account-continuity integration with VVAULT. Distribution history connects the request to the exact release and observed destination. Preserve durable local state and require a verified handshake for account-scoped persistence and retrieval.

Use the authorized VVAULT profile across supported host surfaces. Verify the relevant write, retrieval, and continuity behavior for each integration. Website availability and account-scoped persistence are separate observations.

**History anatomy**

```text
Distribution request
       ├── Original intent and product identity
       ├── Artifact / deployment revision
       ├── Preview and authority reference
       ├── Destination operation and responses
       ├── Verification and first-use evidence
       └── Recovery, later changes, and final receipt
```

The composer, control panel, and diagnostics refer to the same request history. They do not create competing release records.

**Persistence flow**

```text
drbt operation
      ↓
Durable local event + receipt
      ↓
Verified VVAULT handshake available?
      ├── No → Preserve local state and visible sync status
      └── Yes
            ↓
          Write under the authorized account + product
            ↓
          Verify receipt identity and persistence
            ↓
          History accessible from supported host surfaces
```

A persistence retry reuses the receipt's identity; it does not repeat the distribution effect. If an operation's contract requires remote durability before release, show that dependency explicitly. Otherwise a temporary VVAULT outage should not erase local evidence or create a duplicate publication.

**Receipt anatomy**

```text
Request:             {request identity}
Product / revision:  {canonical product and source revision}
Artifact:            {version and digest / deployment reference}
Destination:         {provider, account, product record}
Target:              {OS / host / territory / track as applicable}
Audience:            {approved visibility}
Operation:           {authorized change and provider reference}
Execution route:     {tool / workflow and external operation references}
Observed result:     {what the destination actually reported}
Consumer check:      {listing, install, launch, or playback result}
Recovery:            {remaining work / restored state}
Evidence:            {timestamps and durable references}
```

This is required meaning, not a replacement for an existing receipt schema. Keep credentials, access tokens, private keys, and personal device data out of receipts and distributed artifacts.

**Account continuity target**

```text
Host A → Durable request history → Authorized VVAULT account
                                            ↓
                                         Host B
                                            ↓
                                Restore history, not credentials
                                            ↓
                                Re-establish applicable access
                                            ↓
                                Inspect destination state
                                            ↓
                                Resume remaining authorized work
```

A second device must reconcile the destination and operation ownership before taking over. Possessing an old receipt does not confer publishing authority.

---

# Signin & Signup

auth owns identity, sign-in, authorized callbacks, and credential handling. drbt identifies the access an operation needs and hands off only when that access is missing or insufficient.

**Three identities**

| Identity | Purpose |
| --- | --- |
| LIFE operator account | Own the request and its authorized history. |
| Provider publisher account | Control the selected application, namespace, domain, server, or media catalog. |
| Consumer account or fresh profile | Verify the audience's actual access without relying on publisher privileges. |

These identities can belong to the same person while granting different capabilities. An authenticated editor or browser does not itself grant authority to publish.

**Publisher handoff**

```text
Prepared operation
       ↓
Resolve named connection + required scope
       ↓
Valid access already available?
       ├── Yes → Return directly to the scoped operation
       └── No
             ↓
           auth handoff in the existing host
             ↓
           Correct provider account + approved access
             ↓
           Supported callback returns to the same request
             ↓
           Verify publisher / namespace / resource identity
             ↓
           Resume the preserved release preview
```

Reuse established sessions and permissions within their scope. Device setup and new permissions use the host and operating system's supported flows. Settings retain the place to inspect, change, or revoke connections.

No provider sign-in is required for a local rehearsal that has no provider dependency. Merely viewing a public product page should not force publisher authentication.

**Visitor-to-product flow**

```text
Product website / store / host listing
                ↓
          Obtain or open product
                ↓
      Product requires account access?
          ├── No → First use
          └── Yes
                ↓
              Product-owned auth flow
                ↓
              Return to installed product / browser app
                ↓
              First use in the intended location
```

Verify return destinations and account boundaries through the product's own auth contract. A callback URL written in documentation is not proof of a working sign-in flow. drbt records the verified route without creating a second identity system.

---

# GUIX (top to bottom, left to right)

1. Product identity and source revision.
2. Distribution target and visibility.
3. Artifact, metadata, and download instructions.
4. Release preview and approval.
5. Result, receipt, and supported recovery.

The host owns the shell and its agent handles the conversation. drbt contributes distribution capabilities and the applicable control, diagnostic, and settings surfaces. Product websites serve visitors independently of the operator's session.

**Operator surface**

```text
┌─────────────────────────────────────────────────────────────┐
│ EXISTING AGENT CODER / SUPPORTED HOST                       │
├──────────────────────────────┬──────────────────────────────┤
│ Editor / existing preview    │ Existing conversation        │
│                              │                              │
│ Product rubric               │ Distribution request         │
│ Release metadata             │ Proposed route               │
│ Product index                │ Release preview              │
│ Download instructions        │ Decision / progress          │
│                              │ Result + receipt             │
├──────────────────────────────┤                              │
│ Native drbt control surface  │ Existing agent composer      │
│ Releases / diagnostics       │ [Describe intended outcome]  │
└──────────────────────────────┴──────────────────────────────┘
```

This is a responsibility layout. It does not require rebuilding the host, adding a second chat, or fixing panels to these positions.

**One request, one history**

```text
Composer ────────────────┐
                        │
Editor / release files ─┼──→ Distribution request
                        │              ↓
Native controls ────────┘       Resolved product + target
                                       ↓
                                Preview and authority
                                       ↓
                                Execution and verification
                                       ↓
                                Same conversation + receipt
```

When structured input is useful, show it in the existing request. Preserve its draft and context when the operator opens documentation, authenticates, inspects an artifact, or returns later.

**Release preview**

```text
┌─────────────────────────────────────────────────────────────┐
│ [glyph] Prepare distribution: {product}                     │
│                                                             │
│ Product / source     {name} • {revision}                    │
│ Artifact             {version} • {digest summary}           │
│ Destination          {provider} / {product record}          │
│ Publisher            {resolved account or namespace}        │
│ Platform / host      {supported target}                     │
│ Channel              {private test / approved channel}      │
│ Audience             {actual visibility}                    │
│                                                             │
│ Proposed change      {what will change at the destination}  │
│ User experience      {where users arrive and what they do}  │
│ Timing / costs       {only where applicable}                │
│ Verification         {listing + access + first-use checks}  │
│ Recovery             {supported restoration or next step}   │
│                                                             │
│ [View presentation] [Inspect artifact] [View instructions]  │
│                                                             │
│ [Approve operation]       [Modify]       [Reject]           │
└─────────────────────────────────────────────────────────────┘
```

Use clear action names: **Prepare private preview**, **Submit for review**, **Deploy test release**, or **Publish approved release**. A generic Continue button must not conceal a visibility change. When the operation is already authorized, show that scope and proceed without asking for the same approval again.

Technical identifiers remain available in details. The main preview explains the product, audience, action, and outcome in ordinary language.

**Deployment from the existing conversation**

The operator can request a deployment from a supported agent thread that has the correct product context and authorized connection. The host resolves the existing route and returns its result in that conversation. A new thread reuses the product's deployment configuration; it does not restart infrastructure setup.

```text
Request
  Deploy the selected production revision of {product} to {approved host}.

Resolved operation
  Product + exact revision + existing deployment workflow
  Named authorized connection + target + verification scope

Action
  Invoke or observe the existing production deployment

Verification and receipt
  Workflow run + expected and deployed revisions
  Frontend / backend release match + readiness + public result
  Outcome + any pending check or supported recovery
```

The interaction is one objective, one coordinated operation, and one verified result. The preview identifies the existing pipeline, deployment trigger, and affected components where relevant. The agent handles ordinary orchestration; the user receives the outcome and can inspect the underlying run and receipt.

**Consumer journey**

```text
Discover product
      ↓
Open shared product index or supported listing
      ↓
Select an available route
      ├── Native product → Correct OS / architecture build
      ├── Host extension → Correct host / registry
      ├── Cloud application → Open approved application URL
      └── Media / asset → Open the intended service or catalog
      ↓
Obtain access through the destination's normal flow
      ↓
Product-owned onboarding / first use
      ↓
Observable result in the intended application
```

**Platform selection**

```text
Load shared product index
       ↓
Detect visitor platform where available
       ↓
Supported, released route identified?
       ├── Yes → Preselect that route
       └── No  → Show supported choices without guessing
       ↓
Always show manual platform selection
       ↓
Visitor selects a platform / architecture / host
       ↓
Update version, requirements, instructions, and action
       ↓
Open that exact download, store listing, or hosted app
```

Automatic selection is a convenience, not an installation decision. A visitor may download for another machine. An explicit selection persists during the interaction and is not overwritten by later detection.

```text
Product: {native product}

Platform    [ Windows ▼ ]     Architecture [ supported choice ▼ ]
Release     {version and channel}
Action      [ Download for Windows ]

Other choices remain visible.
Unreleased choices explain availability; they do not offer fake downloads.
```

Verify automatic selection, manual switching, unknown-platform behavior, and the actual destination for every exposed choice. One successful OS release does not publish another.

**Cloud applications and host browsers**

A cloud application uses its approved application URL. A native host has its own supported build and installation route. An application embedded in a host uses that host's applicable permission contract.

```text
Cloud product index → Open approved application URL

Native host → Install supported host build
                    ↓
              Open embedded application
                    ↓
              Use the host's applicable permissions
```

Verify the actual product form and entry point. Keep the hosted application, native host, and their respective release identities explicit in the distribution record.

**Control panel**

```text
┌─────────────────────────────────────────────────────────────┐
│ drbt                                                        │
│ Product [selected product ▼]      [Prepare distribution]    │
├─────────────────────────────────────────────────────────────┤
│ Destination        Version     Audience      Observation    │
│ {registry}         {version}   Public        {result}       │
│ {test track}       {version}   Test          {result}       │
│ {hosted site}      {revision}  Public        {result}       │
├─────────────────────────────────────────────────────────────┤
│ [Open destination] [Inspect receipt] [Resume eligible work] │
│                                                             │
│ Release details    Reachability    Discovery    History     │
└─────────────────────────────────────────────────────────────┘
```

Rows come from actual selected or registered release records, including discovered existing deployments. **No drbt distribution requests yet** means that drbt has no recorded requests; show **Discover existing product** and **Prepare distribution** as appropriate. Discover and reconcile an already-live product before creating a new release record. A planned provider does not appear as a successful integration.

Keep release availability and product functionality visible separately. Show the deployed identity, delivery result, named functional check, observation time, and evidence source. A successful deployment remains visible alongside any failed product workflow.

**Partial completion**

```text
One product release request
       ├── Destination A → Verified available
       ├── Destination B → Provider review pending
       └── Destination C → Uncertain submission; reconciling
```

The summary preserves these individual results. Resume only unresolved work. A completed destination is not republished because another destination is still processing.

**Diagnostics**

Show the observed failing boundary and useful next action:

```text
Product route: {canonical URL}

DNS                 {observed answer and timestamp}
TLS / HTTPS         {connection result}
Origin / tunnel     {observed route status}
Served product      {identity and release match}
Download / open     {destination and availability}
First use           {verification result}
Product workflow    {named scenario and functional result}
Discovery           {eligibility / observed listing state}

[Evidence] [Receipt] [Supported recovery]
```

An expired session routes to auth; an unavailable product process routes to START or the product's health capability; an incorrect public route stays within drbt's reachability responsibility. The operator receives one coordinated result instead of manually relaying messages between Wizards.

**Settings**

```text
drbt Settings
├── Products and canonical index addresses
├── Named provider connections and publisher identities
├── Add custom destination / manage saved destinations
├── Supported hosts, destinations, and release channels
├── Visibility and applicable release preferences
├── Verification and bounded recovery preferences
└── Receipt location and verified VVAULT connection
```

Expose supported settings only. Secret values remain with auth or the host's credential facility. Inspecting a release never activates it; opening a receipt never repeats its operation.

**Add custom destination**

The operator can add an unlisted destination from the existing composer or settings and return to the release they were preparing. Reuse a saved account connection and compatible adapter where available. Ask only for information that cannot be resolved from the product, existing configuration, or requested operation.

```text
Add custom destination

Name                  {recognizable destination name}
Address or tool       {service URL / registry / existing workflow}
Account               {existing connection or connect account}
Publish               {what this destination will receive}
Audience access       {where the intended audience obtains it}

[Check connection]     [Save destination]

Result
  Resolved destination and account
  Available operations and any missing capability
  Consumer verification and supported recovery

[Return to release]
```

Keep protocol details and operation mappings in inspectable details. A connection check establishes access; an actual test publication is a separately visible operation under the applicable authority. Show the available operations precisely, including when a destination can only be inspected or still needs an adapter. Saving a definition preserves the current draft and does not publish it.

Saved destinations can be inspected, revised, reused, or disconnected. Preserve their release history and the definition revision used by each operation. A change of destination, account, or audience is resolved against the current authorization before use.

**First-use result**

The consumer check starts with the access level the intended audience actually receives. It verifies the current advertised artifact and instructions without inheriting the publisher's local build, cached installation, or elevated access. Existing user profiles remain intact.

For a Wizard, the visible result may be installation followed by a meaningful first request in a supported composer. For an application it may be opening and using the core function. For media it may be the correct listing and authorized playback. The product rubric defines the particular first-use action.

Record the expected behavior and actual result for the selected scenario. Public availability and functional acceptance remain independent observations. Passing one selected first-use check only closes that check.

---

# Security

> *Reliability when distribution matters. Recovery without unnecessary human intervention. Clear ownership of every external effect.*

- **Reliability:** Deliver the approved artifact to the intended destination and establish the actual consumer experience.
- **Resilience:** Use Automatic Rolling Resilience (ARR) to restore ordinary interrupted work within established authority.
- **Authority:** Resolve the exact product, artifact, destination, account, channel, and visibility before an external effect. Existing approval persists within that scope; expanded scope needs an appropriate new decision.
- **Identity:** Refuse a changed artifact, mismatched publisher, unknown host, or unresolved destination before dispatch. An approved name is not a substitute for matching bytes and provider identifiers.
- **Confidentiality:** Keep credentials and signing secrets outside packages, public pages, and receipts. A test bundle carries neither credentials nor the original operator's authority.
- **Evidence:** Verify provider state and the required consumer result. A successful request or a locally written receipt does not prove publication.
- **Recovery:** Reconcile uncertain external results before another attempt. Restore a known prior state only through a supported, authorized recovery operation.
- **Visibility:** Treat public release, broader audiences, DNS changes, and account changes as explicit effects. Private-test authority does not silently expand into them.

A shared deployment identity remains restricted to its authorized product targets, paths, services, and operations. Reuse the established connection within that scope. Access to the controller does not authorize unrelated deployments.

**ARR**

```text
Interrupted or failed operation
          ↓
Restore durable request and operation identity
          ↓
Inspect actual destination state
          ├── Effect completed
          │       ↓
          │     Verify and attach result; do not repeat
          │
          ├── Effect absent + retry is supported
          │       ↓
          │     Recover prerequisite within existing authority
          │       ↓
          │     Bounded retry → Verify → Receipt
          │
          └── Effect uncertain
                  ↓
                Continue bounded reconciliation
                  ↓
                Preserve state and report genuine blocker
                if autonomous resolution is unavailable
```

Provider review, DNS cache refresh, and search-engine processing are normal pending states when evidence supports them. Waiting does not justify duplicate submissions. An unsupported rollback must not be advertised as available.

Recovery states which components it can restore and verifies the resulting release. A static-frontend restore, backend revision restore, and database recovery have different effects. Record configured recovery separately from recovery that has been exercised successfully, with evidence for the components actually restored.

**WHAT IS A BLOCKER?**

A blocker is the specific missing authority, identity, supported capability, required artifact, or external result that prevents the requested outcome. Ordinary repairable failures remain drbt's responsibility within the approved work. Report what is known, what recovery was attempted, and the smallest unresolved dependency.

---

# Modular Deterministic Branching Orchestration

Governing contract: the LIFE Technology MDBO specification. drbt implements it at the distribution capability boundary; it does not define a competing orchestration architecture.

**Intent → mapped capability → eligible registered Realization → scoped operation → verified outcome.**

Use the shallowest sufficient eligible capability. Resolve the pinned map and registry, CapabilityID, operator, Realization digest, authority, and verification requirement before dispatch. Record those references in the execution evidence.

**Capability resolution**

```text
User intent + selected product
             ↓
Resolve distribution capability under MDBO
             ↓
Defined and permitted capability?
             ├── No → Explain unsupported requirement
             └── Yes
                   ↓
                 Eligible registered Realization?
                   ├── Yes → Scope and preview operation
                   └── No
                         ↓
                       Authorized capability-development path
                         ↓
                       Candidate + START materialization
                         ↓
                       Independent validation and registration
                         ↓
                       Resolve again before normal execution
```

Where the governing MDBO contract permits `selfGrow`, it may produce a candidate for a defined capability. Generated text is not executable authority. Undefined or reserved capabilities cannot be invented to satisfy a distribution request.

**Adapter anatomy**

```text
Distribution Library entry
       ├── What can be distributed
       ├── Provider and delivery route
       ├── Account / publisher / product identity
       ├── Supported artifact and target constraints
       ├── Read / preview / submit / publish capabilities
       ├── Observable success and pending states
       ├── Reconciliation / withdrawal / rollback support
       └── Official documentation + verification provenance
```

Each operation is supported independently. An adapter that can inspect a listing does not automatically gain publishing or removal capability. An authenticated provider dashboard can serve a defined operator step where appropriate; it does not establish an automated native adapter.

A custom destination can bind new configuration to an existing eligible Realization. Validate that configuration against the Realization's supported interface and operation contract. Another endpoint using the same supported contract can reuse the adapter. If publication or verification behavior differs, resolve another eligible capability; use the capability-development path only when the required behavior has no eligible implementation. A connection definition supplies configuration and authority references; operation eligibility still comes from the registered capability.

Resolve the selected tool's actual account, project, workflow, configuration, and authority. Carry the approved artifact identity and returned run, submission, deployment, or publication references through the request history. Observe asynchronous work and reconcile uncertain outcomes before another dispatch. Combine each tool's result with the required consumer check to establish completion of the whole distribution objective.

**Adopt an existing deployment capability**

```text
Discover existing CI + controller + product configuration
                       ↓
Resolve an eligible registered deployment Realization
                       ↓
Bind intended revision + target + authority + recovery scope
                       ↓
Invoke or observe the established entry point
                       ↓
Track the provider run and remote deployment state
                       ↓
Compare actual revision and product checks with the request
                       ↓
Persist the drbt receipt
```

The CI event receiver and deployment controller have separate responsibilities. A server-side workflow configuration describes the selected target; the configured event receiver initiates the operation. Reuse the existing workflow, named credential, and dispatcher when eligible, and observe a deployment already underway before considering another dispatch.

Validate and register the drbt integration independently of its underlying CI route. Bind the intended revision, verify the outcome, and preserve durable operation state for recovery.

**Reusable operations**

```text
Inspect artifact          Resolve publisher identity
Compare digest            Read destination state
Validate metadata         Preview listing or page
Inspect DNS               Verify HTTPS response
Verify SSH host           Stage approved build
Submit exact release      Observe provider operation
Verify consumer route     Reconcile interrupted effect
Restore supported state   Persist receipt
```

These are conceptual capability families, not invented registry identifiers. Compose eligible existing capabilities to match the product. Add a reusable missing capability when necessary rather than hardcoding one product's successful answer.

**Distribution execution**

```text
Resolved operation
       ↓
Pin artifact + metadata + target + authority
       ↓
Compare with current destination state
       ├── Already satisfied → Verify existing result
       ├── Changed / unresolved → Revise or stop before effect
       └── Eligible change
                 ↓
               Record operation intent
                 ↓
               Dispatch through registered Realization
                 ↓
               Observe destination operation
                 ↓
               Verify intended consumer outcome
                 ↓
               Durable receipt
```

A provider's own processing can be asynchronous or nondeterministic. Determinism here concerns drbt's rules for selection, authority, dispatch, interpretation, and recovery; it does not promise identical provider timing.

**Low processing runtime**

```text
Optional AI-assisted planning or presentation
                    ↓
            Validated distribution inputs
                    ↓
          Deterministic native operation
                    ↓
       Observe → Evaluate → Execute → Verify
                    ↓
            Durable result and receipt
```

Keep routine repeat checks independent of a live model. Report engineering, creative, or audit model use separately. Use chronos for scheduled operations when required; do not create another temporal engine inside drbt.

---

# SEO

drbt makes the approved product understandable and findable across its own website, search engines, and supported distribution catalogs. Discoverability begins with accurate product identity and a working route to actual use.

**Discovery anatomy**

```text
Canonical product identity
          ↓
Public product index
          ├── Useful visible description and practical examples
          ├── Title + description + canonical URL
          ├── Approved images and social preview
          ├── Supported platform and release information
          ├── Documentation and internal navigation
          └── Correct download / install / open destination
          ↓
Crawler and catalog eligibility
          ↓
Observed listing / indexing / discovery
          ↓
Visitor reaches the intended product
```

**Inputs and product behavior**

| Input | drbt's responsibility |
| --- | --- |
| Product rubric and approved claims | Use the product's actual purpose, supported capabilities, audience, and terminology. |
| Canonical index address | Keep preferred URL, redirects, navigation, and sitemap references coherent. |
| Release and platform records | Expose available routes without advertising unsupported downloads. |
| Page and listing assets | Match name, glyph, screenshots, description, and owner across discovery surfaces. |
| Public visibility | Keep private previews outside the public discovery workflow. |
| Authorized search or catalog connection | Inspect supported reports and submission results with their observation time. |

**Website discovery workflow**

```text
Approved public product
          ↓
Inspect index page and primary access route
          ↓
Check content, metadata, canonical URL, and crawl eligibility
          ↓
Issue found?
          ├── Yes → Prepare exact correction
          │          ↓
          │        Apply within approved content scope
          │          ↓
          │        Verify the served result
          │          ↓
          └── No ──→ Continue with verified page
                               ↓
                     Check navigation and sitemap references
                               ↓
                     Submit discovery request where supported
                               ↓
                     Observe actual search / catalog state
                               ↓
                     Receipt: eligible, pending, indexed,
                     excluded, or otherwise observed
```

Successful technical checks do not guarantee indexing or ranking. A sitemap assists discovery; it is not a publication receipt. Canonical signals should identify the same preferred page. These distinctions follow Google's [technical requirements](https://developers.google.com/search/docs/essentials/technical), [sitemap guidance](https://developers.google.com/search/docs/crawling-indexing/sitemaps/overview), and [canonical URL guidance](https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls).

**Public and private content**

`robots.txt` controls crawler requests; it is not access control. A blocked URL may still appear in search, and a crawler must be able to retrieve a page to observe its `noindex` directive. Keep private artifacts behind actual authorized access. See [Google's robots.txt guidance](https://developers.google.com/search/docs/crawling-indexing/robots/intro).

**Shared index and platform choices**

Keep the product description and supported-platform information available on the shared index. OS detection adjusts the visitor's action, while explicit selectors remain usable. Do not create contradictory product identities or force a crawler into a device-specific dead end.

**Search preview**

```text
Preview — proposed presentation

Product Name | LIFE Technology
{canonical product URL}
{Accurate description of the product's practical purpose.}

[Open page] [Inspect metadata] [Inspect access route]
```

This previews supplied metadata; the search engine controls its displayed result. Structured data must describe the actual page and eligible product rather than fabricate ratings, availability, or capabilities.

**Marketplace discovery**

```text
Approved listing
       ↓
Check name, publisher, category, description, and product links
       ↓
Observe discovery in the intended host or catalog
       ↓
Open exact product record
       ↓
Verify install / open / play action
       ↓
Record destination, query or route, audience, and timestamp
```

Search position, catalog visibility, direct-link availability, and installation success are separate observations. If authorized analytics are available, report their source and time window; do not infer installs from page views.

**Example and recovery**

For a host extension, the product index describes its function, links to the verified registry entry, and offers the correct supported-host route. If the page is indexable but search inclusion is pending, record that state. If the primary link points to an unintended private artifact, correct the release mapping within scope and verify it before representing the public route as complete.

---

# HTTP

drbt verifies and maintains the public delivery route from an approved URL to the intended page, release asset, application, or distribution endpoint. HTTPS verification includes transport trust and the identity of the content actually served.

**Reachability anatomy**

```text
Approved hostname
       ↓
DNS answer
       ↓
Trusted HTTPS connection
       ↓
Expected redirect chain
       ↓
Correct final product page / endpoint
       ↓
Correct primary action
       ↓
Approved artifact or working hosted application
```

**Inputs**

Resolve the starting URL, expected final hostname, product identity, release reference, allowed visibility, and expected download or launch destination. A GoDaddy registration does not establish where the website is hosted; inspect the actual route.

**Verification workflow**

```text
Approved URL
     ↓
Resolve and connect
     ├── Connection unavailable → Classify DNS / TLS / origin issue
     └── Connection established
             ↓
           Follow expected redirects within a bounded chain
             ↓
           Inspect final URL, response, and product content
             ├── Wrong product / parking page / stale release
             │        ↓
             │      Record mismatch and resolve the owning layer
             └── Expected product
                      ↓
                    Exercise download / install / open route
                      ↓
                    Match artifact or hosted release
                      ↓
                    Record visitor-facing result
```

**Response interpretation**

| Observation | Meaning for drbt |
| --- | --- |
| Successful response, correct content | Continue with the product-specific access check. |
| Successful response, wrong content | Reachable address with a product mismatch. |
| Correct live page, required product action fails | Delivery is available while functional acceptance remains failed or incomplete. Preserve the deployed identity and route the product failure to its responsible capability or development work. |
| Accepted request still processing | Preserve the provider operation and observe its completion. |
| Expected redirect | Continue to the approved final destination. |
| Unexpected redirect or loop | Explain the route mismatch. |
| Authentication required | Verify whether that matches the intended audience. |
| Missing resource | Record which promised page or artifact is unavailable. |
| Rate limit or transient service failure | Honor the provider's retry conditions and use bounded recovery. |

HTTP acceptance and completed processing differ; in particular, `202 Accepted` does not establish completion. Retries of operations with external effects require appropriate idempotency or evidence that the first attempt was not applied. See [RFC 9110, HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110.html).

**Artifact and hosted-product checks**

```text
Download route                         Cloud application route
      ↓                                          ↓
Expected file and media type            Expected application identity
      ↓                                          ↓
Version / platform / digest             Intended deployed revision
      ↓                                          ↓
Supported install and first use         Supported login / open / first use
```

For downloadable assets, check the retrieved bytes against the approved release. For stores that repackage or sign builds, preserve the submitted digest and relate the observed delivery to the provider's build identity rather than pretending the bytes must be identical.

For a cloud product, verify the deployed application and its usable entry point. A source archive or healthy landing page establishes a different outcome from the application's defined user workflow.

**Coherent application verification**

```text
Approved release reference
        ↓
Served index references the intended frontend assets
        ↓
Backend identity and canonical readiness match the release
        ↓
Required database / storage contract is satisfied
        ↓
Authorized first-use action succeeds through the public route
```

Select these checks from the product's contract. Verify canonical service identity, applicable schema and storage compatibility, and the served frontend where relevant. An authorized object-read check verifies the expected bytes and content type when the contract requires it. Local readiness, public frontend delivery, and meaningful first use remain separate observations.

Preserve independent results for deployment, reachability, and the named product workflow. A successful service-readiness check establishes only its defined boundary.

**Website deployment and recovery**

```text
Approved page / application revision
                 ↓
Stage on the supported hosting route
                 ↓
Verify staged product and access links
                 ↓
Activate approved public revision
                 ↓
Verify public response and first use
                 ├── Pass → Receipt
                 └── Failure
                        ↓
                      Inspect destination state
                        ↓
                      Restore supported prior revision
                      or report the precise unresolved condition
```

Use observed cache and deployment state to distinguish a stale response from a failed publication. A cache purge or rollback is a scoped change, not a reason to alter unrelated services. An interrupted upload begins with inspection of the remote operation.

**Visible result**

```text
URL:               {requested address}
Final address:     {observed address}
Transport:         {verified connection result}
Product / release: {observed identity}
Primary action:    {download / store / hosted application}
Consumer result:   {observed outcome}
Checked at:        {timestamp}
```

The tangible outcome is the expected product at the expected address, with the advertised action working for its intended audience.

---

# SSH

drbt uses supported SSH capabilities to inspect and deploy to an approved remote host. The operator should be able to identify the machine, preview the exact release change, and inspect its result without manually coordinating an ordinary deployment.

**Remote deployment anatomy**

```text
Named connection
       ├── Intended provider resource / server identity
       ├── Verified SSH host identity
       ├── Authorized remote account
       ├── Product destination and service
       ├── Approved artifact and revision
       └── Supported verification and recovery
```

The server's host identity and the connecting user's authentication are separate checks. A changed key requires reconciliation with the intended server. The [OpenSSH manual](https://man.openbsd.org/ssh) and [DigitalOcean's SSH troubleshooting guidance](https://docs.digitalocean.com/support/how-to-troubleshoot-ssh-protocol-issues/) explain those boundaries.

**Existing Droplet deployment example**

The recorded VVAULT installation in the [supplied Droplet deployment history](https://chatgpt.com/library?file_id=libfile_fde3_f-e351820d4428819199bfe024aef49283_2521611125808191ac9d8305eca86b58&account_id=personal) illustrates an existing route that an eligible drbt adapter can discover and coordinate. Resolve its current configuration and contract before use.

```text
Manual workflow dispatch / authorized push to production
                         ↓
          .github/workflows/deploy-ci.yml
                         ↓
      SSH as deploy using named VVAULT_DEPLOY_KEY
                         ↓
     /opt/deploy/trigger/deploy-trigger.sh vvault
                         ↓
                /opt/deploy/deploy.sh
                         ↓
           /opt/deploy/workflows/vvault.yml
                         ↓
        /opt/deploy/trigger/deploy-vvault.sh
                         ↓
       Build + publish + restart + verify readiness
```

The repository holds the product script and target configuration; the server holds the installed copies:

| Role | Recorded location |
| --- | --- |
| CI entry point | `.github/workflows/deploy-ci.yml` |
| Versioned product deployment script | `scripts/deployment/droplet-deploy-vvault.sh` |
| Installed product deployment script | `/opt/deploy/trigger/deploy-vvault.sh` |
| Versioned target configuration | `scripts/deployment/vvault.yml` |
| Installed target configuration | `/opt/deploy/workflows/vvault.yml` |
| Application checkout | `/opt/vvault-public` |
| Published frontend | `/var/www/vvault` |
| Deployment backups | `/opt/deploy/backups/` |

These paths are discovery references for this recorded installation. Resolve the actual paths and service contracts for each selected product and environment.

The design centralizes dispatch and uses the restricted `deploy` account across authorized product targets. The example reuses `VVAULT_DEPLOY_KEY`; its name identifies the credential without exposing its value or requiring duplicate secrets. Each configured target keeps its own paths, services, revision, and verification requirements.

The recorded normal path includes deployment locking, dependency installation, a frontend build, backup, publication, service restart, and canonical readiness checks. Bind the approved revision and compare the resulting deployed commit when adopting the route. Exact triggering-commit pinning must be verified independently of branch selection. Validate supported recovery against the components it actually restores.

**DigitalOcean example**

```text
Approved DigitalOcean server
              ↓
Match provider resource and trusted SSH host identity
              ├── Unknown / changed → Resolve machine identity
              └── Matched
                    ↓
                  Authenticate named account through auth
                    ↓
                  Read-only environment inspection
                    ↓
                  Confirm destination and deployment capability
                    ↓
                  Stage exact approved artifact
                    ↓
                  Verify staged content
                    ↓
                  Activate approved release
                    ↓
                  Verify service and public HTTP route
                    ↓
                  Receipt
```

A read-only connection test can complete on its own. It does not silently proceed to deployment. When deployment is already approved, continue through its verified result without repeatedly asking for the same authority.

**Deployment preview**

```text
Product:         {product and source revision}
Host:            {resolved server identity}
Connection:      {named connection; no secret displayed}
Destination:     {approved deployment location}
Change:          {release activation or supported update}
Artifact:        {version and digest}
Verification:    {service check + public route + first use}
Recovery:        {supported prior release / reconciliation}
```

Inspect the environment's actual service manager, storage layout, and deployment contract rather than assuming a particular distribution, shell, container runtime, or privilege level. Use only the selected capability's permitted operations.

When an existing controller owns the product's deployment, this preview resolves that controller and its supported target. drbt's adapter invokes the established route and observes its run; the generic workflow above is not a requirement to rebuild or bypass a functioning pipeline.

**Interrupted deployment**

```text
Connection lost
      ↓
Reconnect after identity and access checks
      ↓
Inspect remote operation and active revision
      ├── Completed → Verify product; recover receipt
      ├── Staged only → Resume eligible activation
      ├── Absent → Retry supported stage within authority
      └── Uncertain → Reconcile before any repeated effect
```

Do not disable host verification to make a connection succeed. Use the established trusted identity or provider-side evidence to resolve changes. Keep keys and passwords with auth or the host's credential facility.

START or the product's health capability owns startup repair where applicable; drbt coordinates that dependency and verifies that the resulting deployment is reachable. A successful shell command alone is insufficient evidence of a usable release.

If GitHub Actions has already dispatched the remote operation, losing the editor session or SSH connection does not establish deployment failure. Reconcile the existing workflow run, controller state, and active revision before another dispatch. The receipt relates the expected revision, actual revision, target, CI run, verification results, and any recovery performed.

**Tangible outcome:** The intended revision is running on the intended server and reachable through its approved address, with a receipt tying the artifact, host, deployment, and public observation together.

---

# DNS

drbt connects an approved domain or hostname to the intended product and proves the route beyond the DNS control panel. It resolves the actual registrar, DNS authority, edge or tunnel route, and application origin before changing records.

**Ownership and routing anatomy**

```text
Domain registration
       ↓
Delegated authoritative nameservers
       ↓
Hostname records
       ↓
Hosting / edge / tunnel destination
       ↓
Intended origin service
       ↓
Verified product over HTTPS
```

Registrar, authoritative DNS provider, tunnel connector, and hosting provider can be different parties. GoDaddy's [DNS management guidance](https://www.godaddy.com/help/manage-dns-records-680) makes nameserver configuration central to where records are managed.

**Record scope**

| Record purpose | What drbt resolves |
| --- | --- |
| Host address or alias | The approved hostname and exact target. |
| Provider or domain verification | The named verification requirement and owning auth/provider flow. |
| Delegation | The intended authoritative provider and the effect of changing it. |
| Existing mail and other services | Dependencies that must remain intact during the selected product change. |

Show only the records needed for the requested operation. A product hostname change does not authorize replacing the zone or altering unrelated email records.

**Inspect and change workflow**

```text
Approved domain / hostname
             ↓
Identify authoritative provider and current records
             ↓
Compare expected product route with observed state
             ├── Already correct → Verify resolver and HTTPS result
             └── Change needed
                   ↓
                 Preview exact record delta and affected service
                   ↓
                 Apply existing or newly established authority
                   ↓
                 Write supported record change
                   ↓
                 Verify authoritative answer
                   ↓
                 Observe relevant resolver answers
                   ↓
                 Verify edge / tunnel / origin route
                   ↓
                 Verify expected product over HTTPS
                   ↓
                 Receipt
```

**cloudflared route**

```text
Public hostname
      ↓
Authoritative DNS record
      ↓
Cloudflare tunnel hostname route
      ↓
Running cloudflared connection
      ↓
Configured origin service
      ↓
Expected product response
```

`cloudflared` is the connector, not the registrar or the DNS zone itself. A DNS record and tunnel availability are separate: a hostname can resolve while its tunnel is unavailable. Verify each part of the route using the [Cloudflare Tunnel routing contract](https://developers.cloudflare.com/tunnel/concepts/routing/).

**Propagation and recovery**

```text
Record change accepted
          ↓
Authoritative answer correct?
          ├── No → Reconcile provider operation
          └── Yes
                ↓
              Resolver still returning previous state?
                ├── Yes → Observe within bounded timing policy
                └── No  → Verify service route
                              ↓
                            Intended product reachable?
                              ├── Yes → Receipt
                              └── No  → Inspect tunnel / origin / HTTP
```

Record timestamps and relevant TTL observations; do not promise a universal propagation deadline. Repeating the same write is not a remedy for a cache still holding the previous answer.

Retain the prior approved record state. If the applied change breaks the intended route, use the supported recovery to restore that state within scope, then verify the result. A delegation change has a different impact from adding a single hostname and must be previewed accordingly.

**Visible DNS result**

```text
Hostname:              {approved name}
Authoritative provider: {resolved provider}
Record change:         {before → approved after}
Authoritative answer:  {observed result}
Resolver observation:  {result and time}
Tunnel / origin:       {applicable observed state}
HTTPS product check:   {expected identity and response}
```

**Tangible outcome:** The product's name leads to the intended working product. A saved DNS record is one piece of that evidence.

---

# Distribution Library

The Distribution Library maps distribution destinations and delivery routes. It connects the product or work being released to the provider, publisher identity, supported capability, presentation requirements, and evidence needed to establish the intended outcome.

An eligible route may use the user's existing release, deployment, publishing, or SEO service. Record that service's role and operation references alongside the destination so drbt can coordinate and verify the complete result.

Each original destination heading is retained below. A catalog entry can be documented before its adapter exists. A historical label, including a parenthetical distributor name, must not override current verified routing.

**Provider and destination identity**

Resolve the particular publishing surface. A provider can operate cloud infrastructure, a commercial marketplace, an application store, and other catalogs with different publication contracts.

| Concept | What it identifies |
| --- | --- |
| Provider | The organization operating a service, such as IBM or Oracle. |
| Platform | The environment supporting the product, such as IBM Cloud or Oracle Cloud Infrastructure. |
| Destination | The specific catalog, registry, storefront, hosted project, or internal location receiving the release. |
| Connection | The named account and authorized access used for that destination. |
| Interface and adapter | The supported API, CLI, MCP interface, SSH entry point, or host operation, interpreted through an eligible Realization. |
| Result | The observed release and the intended audience's actual access or first use. |

For example, [IBM Cloud catalog](https://cloud.ibm.com/docs/sell?topic=sell-sw-publish) and [Oracle Marketplace](https://docs.oracle.com/en-us/iaas/Content/Marketplace/overview-marketplace.htm) are concrete distribution destinations. Publishing a marketplace listing and deploying its underlying service retain their own identities and outcomes.

**Entry anatomy**

```text
Destination
├── Product / content types
├── Direct provider or intermediary distribution route
├── Current official reference and observation date
├── Publisher account + application / namespace / catalog identity
├── Artifact, metadata, rights, platform, and territory requirements
├── Available test channels and audience controls
├── Supported drbt operations and registered Realizations
├── Provider review / processing / publication states
├── Consumer discovery and first-use verification
└── Update, withdrawal, reconciliation, and recovery support
```

Keep **catalog knowledge**, **account eligibility**, **adapter capability**, and **verified execution** as separate facts. Current provider documentation describes the route; execution evidence establishes whether drbt can operate it.

**Custom destinations and connections**

The named catalog is an extensible starting set. Operators can add an unlisted public service, private registry, internal publishing system, existing deployment workflow, or their own hosted destination through a supported connection.

Reuse an eligible adapter when the destination follows its supported contract. The operator supplies the missing destination details; drbt resolves the interface, account, capability, and intended result. Where behavior is missing, use the established MDBO capability-development and registration path before enabling that operation. This keeps custom connection setup useful for compatible services while making missing support visible.

Custom destinations use the same release previews, established authority, request history, receipts, and recovery as named catalog destinations. They can be reused across authorized requests and products. Exportable definitions include shareable configuration and adapter references; credentials remain with auth or the host's credential facility.

| Custom destination definition | Required meaning |
| --- | --- |
| Name and destination | The exact account, project, catalog, namespace, channel, or location receiving the work. |
| Interface and adapter | The existing tool or supported protocol and eligible implementation for the requested operation. |
| Connection and authority | The named connection, applicable publisher identity, and already authorized scope. |
| Artifact and metadata | Accepted work, required presentation, and preservation of release identity. |
| Submission and observation | How an operation is identified, how asynchronous processing is followed, and what each provider state means. |
| Consumer verification | Evidence for listing, download, installation, access, playback, or the product's named first-use result. |
| Reconciliation and recovery | How an interrupted operation is checked and which restoration or next action is supported. |

These fields describe the connection contract rather than prescribe a new serialized format.

```text
Destination is not listed
          ↓
Add its address, registry, or existing tool
          ↓
Resolve identity + named connection + intended operation
          ↓
Compatible eligible adapter available?
          ├── Yes → Validate destination configuration
          └── No  → Save definition; report missing support
                    Resolve through the MDBO capability path
          ↓
Continue when the required operation is eligible
          ↓
Show available operations + verification + recovery
          ↓
Save reusable destination and return to the release
          ↓
Apply established authority → Execute → Observe → Verify
          ↓
Receipt linked to destination, adapter, and operation references
```

Successful authentication establishes access. A submission acknowledgment establishes a submission. Mark the requested outcome verified only when its evidence is available. Preserve external operation references and reconcile an uncertain result before dispatching again. A custom webhook or endpoint that only acknowledges receipt can remain a handoff route while downstream publication stays pending or unverified.

**Additional distribution coverage**

The following routes broaden the original named catalog. They are catalog definitions and intended verification requirements; adapter availability and execution evidence are recorded independently. Official references were checked on 2026-11-30. Resolve current provider eligibility and the selected product type when preparing an operation.

| Destination or family | Publishing route and drbt result |
| --- | --- |
| **IBM Cloud catalog** | Onboard through IBM Cloud Partner Center using the applicable [software](https://cloud.ibm.com/docs/sell?topic=sell-sw-publish) or [service](https://cloud.ibm.com/docs/sell?topic=sell-service-publish) route. Preserve version, IBM review, supported visibility, and customer access or deployment evidence. Software and services retain their own commercial and delivery contracts. |
| **Oracle Marketplace** | Resolve the publisher, product, and [approved listing revision](https://docs.oracle.com/en-us/iaas/Content/Marketplace/Tasks/publish-listing.htm). Preserve public or private audience and verify the selected listing and customer fulfillment path. OCI hosting and marketplace publication are separate operations. |
| **Microsoft Marketplace** | Resolve the actual [commercial offer type](https://learn.microsoft.com/en-us/partner-center/marketplace-offers/overview), publisher, release, and fulfillment route. This supplies cloud and business-solution distribution alongside the Microsoft Store, Visual Studio Marketplace, and Xbox routes already below. |
| **Google Cloud Marketplace** | Resolve the applicable product route; [SaaS publication](https://docs.cloud.google.com/marketplace/docs/partners/integrated-saas/submitting) has its own product, pricing, technical integration, and review requirements. Verify the selected offer and customer access independently of Google Play publication. |
| **Alibaba Cloud Marketplace** | Resolve the [vendor, product, delivery model, and supported commercial terms](https://www.alibabacloud.com/help/en/marketplace/alibabacloud-marketplace-vendor-guide). Track approved publication and the intended customer's fulfillment path for the selected offering. |
| **Enterprise application marketplaces** | Keep [Salesforce AppExchange](https://partners.salesforce.com/s/education/general/AppExchange_Listing?language=en), [ServiceNow Store](https://www.servicenow.com/docs/r/application-development/t_PublishAppsToTheServiceNowStore.html), [SAP Store](https://www.sap.com/partners/succeed-on-sap-store-guide.html), and [Atlassian Marketplace](https://developer.atlassian.com/platform/marketplace/creating-a-marketplace-listing/) as distinct destinations. Resolve each publisher, solution, applicable review, listing, and customer installation or use. |
| **Commerce application ecosystem** | [Shopify App Store](https://shopify.dev/docs/apps/launch/app-store-review/submit-app-for-review) distributes merchant applications. Verify app review, listing, installation, and the intended merchant operation. Publishing an app, deploying a storefront, and publishing store products require their own capabilities. |
| **Browser extensions** | Resolve [Chrome Web Store](https://developer.chrome.com/docs/webstore/publish), [Firefox Add-ons](https://extensionworkshop.com/documentation/publish/submitting-an-add-on/), and [Microsoft Edge Add-ons](https://learn.microsoft.com/en-us/microsoft-edge/extensions/publish/publish-extension) separately. Preserve browser, extension identity, version, review, visibility, and fresh installation. Signing or an unlisted release does not establish public discovery. |
| **IDE plugins** | [JetBrains Marketplace](https://plugins.jetbrains.com/docs/marketplace/uploading-a-new-plugin.html) requires the selected vendor, plugin, supported IDE versions, and channel. Verify the intended listing, consumer installation, and meaningful plugin use in the specified IDE. |
| **Language package registries** | [npm](https://docs.npmjs.com/creating-and-publishing-unscoped-public-packages/) and [PyPI](https://packaging.python.org/en/latest/tutorials/packaging-projects/) are distinct public package routes. Verify namespace, exact version and artifact, intended visibility, fresh installation, and a named import or executable check. Compatible private registries can use custom destinations through eligible adapters. |
| **Release assets and container registries** | [GitHub Releases](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository), [GitHub Container Registry](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry), and [Docker Hub](https://docs.docker.com/docker-hub/repos/manage/hub-images/push/) retain distinct release and package identities. Verify the authorized download or pull by immutable identity, then the required consumer use. |
| **Linux application distribution** | Resolve the [Flathub submission](https://docs.flathub.org/docs/for-app-authors/submission) or [Snap Store publication](https://ubuntu.com/docs/snapcraft/latest/how-to/publishing/publish-a-snap/) contract. Preserve application identity, package or build, channel, review, and consumer installation and launch. |
| **AI models, datasets, and applications** | [Hugging Face Hub](https://huggingface.co/docs/hub/index) has models, datasets, and Spaces with distinct repository types and outcomes. Preserve namespace, revision, visibility, and access conditions. Verify the relevant download or load operation, or the working Space application. |
| **Independent games and digital work** | [itch.io](https://itch.io/docs/creators/getting-started) provides creator publication. Resolve project identity, approved files or browser build, audience, and consumer download or play. Track publication and [search indexing](https://itch.io/docs/creators/getting-indexed) independently. |
| **CMS plugins** | The [WordPress.org Plugin Directory](https://developer.wordpress.org/plugins/wordpress-org/planning-submitting-and-maintaining-plugins/) distributes plugins. Verify the approved slug and release, directory access, installation, and activation or use. Publishing content to a WordPress site is a separate operation. |
| **Additional mobile stores** | [Samsung Galaxy Store](https://developer.samsung.com/galaxy-store/prepare.html) and [HUAWEI AppGallery](https://developer.huawei.com/consumer/en/appgallery) retain their own publisher, app, device, region, review, and installation evidence. A Google Play release supplies no substitute receipt for either store. |
| **Books** | [Amazon Kindle Direct Publishing](https://kdp.amazon.com/en_US/help/topic/GHKDSCW2KQ3K4UU4/) covers Kindle ebooks, paperbacks, and hardcovers. Preserve edition, format, manuscript, cover, metadata, territory, and the resulting retail availability for each selected format. |
| **Direct video publication** | [YouTube video publishing](https://developers.google.com/youtube/data/reference/rest/v3/videos/insert) resolves the authorized channel, uploaded video, processing, visibility, and playback. YouTube Music and Content ID delivery below remain separate catalog and rights-management routes. |
| **Hosted web applications** | [Vercel](https://vercel.com/docs/deployments), [Netlify](https://docs.netlify.com/deploy/create-deploys/), and [Cloudflare Workers / Pages](https://developers.cloudflare.com/pages/) expose deployment routes. Resolve project, revision, environment, and canonical address; verify the delivered product. Hosting a site does not establish a marketplace listing. |
| **Private and custom outlets** | Customer-owned catalogs, internal registries, existing publication systems, and hosted destinations use the custom-connection contract above. Resolve the actual audience and authorized route; verification can establish private distribution without inventing a public listing. |

This coverage is representative and can expand without changing the distribution contract. A newly named destination can reuse a compatible adapter; a new operation must establish its own capability and result. Provider availability is checked independently of the completeness of this list.

**Destination resolution**

```text
Selected work
    ↓
Software / game / asset / audio / video / hosted service?
    ↓
Resolve suitable destination and actual delivery route
    ↓
Match product record, publisher, channel, and audience
    ↓
Current route available and capability eligible?
    ├── No → Explain the exact unsupported or retired route
    └── Yes
          ↓
        Prepare the destination-specific release
          ↓
        Apply scoped authority
          ↓
        Execute and observe independently for this destination
          ↓
        Verify consumer result and retain receipt
```

**Software and game route**

```text
Approved build + product record + presentation
                    ↓
            Supported private / test channel
                    ↓
            Fresh install and product first use
                    ↓
            Required provider review
                    ↓
            Authorized public release
                    ↓
            Listing + fresh consumer install / launch
                    ↓
            Destination-specific receipt
```

The precise order depends on the provider. Beta or review stages remain distinct from public availability. A provider that changes or signs the uploaded build must supply the mapping from submitted artifact to distributed build identity.

**Music and video route**

```text
Approved master / video + artwork + metadata
                    ↓
            Resolve artist / label / rights-holder identity
                    ↓
            Select distributor, destinations, and territories
                    ↓
            Preview release timing and applicable extras
                    ↓
            Submit through the eligible route
                    ↓
            Distributor delivery acknowledgment
                    ↓
            Observe each destination independently
                    ↓
            Correct artist + work + catalog presence / playback
                    ↓
            Per-destination result and receipt
```

A distributor acknowledgment does not establish that every service has accepted or displayed a release. Keep delivered, processing, available, rejected, withdrawn, and unobserved outcomes distinct. Existing artist, app, package, and work identifiers should be resolved before creating a new record.

DistroKid's [published destination list](https://support.distrokid.com/hc/en-us/articles/360013649093-Which-Services-and-Stores-Does-DistroKid-Send-Music-To) is a reference for the music routes below, not evidence of drbt integration. Confirm the actual account's available stores and options for the selected release. The entries specify drbt's intended behavior rather than reproduce provider submission manuals.

## Amazon

Resolve business software, device applications, and music as distinct distribution products. Their accounts, artifacts, and consumer experiences are not interchangeable.

### AWS Marketplace

Prepare the supported commercial software or service offering against the selected seller and product record. Resolve the actual delivery model before choosing an adapter. Preview listing content, offer visibility, and the customer's access or deployment route; any commercial terms remain part of the approved release scope.

**Result:** The intended audience can locate the exact offering and follow its supported fulfillment path. A product draft or seller registration alone does not establish distribution. See the [AWS Marketplace submission guidance](https://docs.aws.amazon.com/marketplace/latest/userguide/product-submission.html).

### Amazon Appstore

Resolve the precise supported Amazon device and OS track. Amazon discontinued its general Appstore route for non-Amazon Android devices; do not present this entry as universal Android distribution. See [Amazon's platform notice](https://developer.amazon.com/apps-and-games/blogs/2025/02/upcoming-changes-to-amazon-appstore-for-android-devices-and-coins-program).

Prepare the correct app record, build, device compatibility, listing, and release audience. **Result:** The approved build is available and usable on the specified supported device family; another device family's success does not substitute.

### Amazon Music (via DistroKid)

Map the approved audio release to the intended Amazon Music artist and work. Preserve its release identity, territory selection, and distributor reference.

**Result:** Record delivery separately from the observed music listing and playback availability. Music-video delivery, when selected, uses its separately supported video route.

## Anghami (via DistroKid)

Resolve the intended artist and approved territory scope before delivery. Preserve title, artist credits, artwork, and release identifiers through the distributor mapping.

**Result:** The correct work appears under the correct artist in the observed eligible catalog. Regional access limits remain part of the result.

## Anthropic

Treat hosted connectors, local components, and plugin bundles as distinct artifact types. The directory route must match the actual component and the intended Claude surface.

### Claude Connectors / MCP Directory

Use the current [connector submission guidance](https://claude.com/docs/connectors/building/submission) and [plugin directory route](https://claude.com/resources/articles/build-plugins-for-claude). Remote MCP services and local components have different distribution paths; current guidance routes local MCP server directory distribution through plugins.

```text
Remote connector / plugin bundle
              ↓
Supported local or developer test
              ↓
Correct directory submission route
              ↓
Provider review and authorized publication
              ↓
Consumer discovery → Add / connect → Meaningful invocation
```

**Result:** Verify the published entry, supported host, required access, and actual invocation. A reachable MCP endpoint or a private local installation does not establish directory distribution.

## Apple

Keep application distribution, recorded music, music videos, and film or television rights and delivery routes distinct.

### App Store Connect

Resolve the approved app record, bundle identity, platform, selected build, presentation, and territory. Use the selected supported test route to verify build identity and the intended consumer experience. Preserve provider review and release-mode choices in the preview. Apple's [publication overview](https://developer.apple.com/help/app-store-connect/manage-your-apps-availability/overview-of-publishing-your-app-on-the-app-store) describes the provider's stages.

```text
Approved app + build
        ↓
TestFlight / supported test route
        ↓
Install and product acceptance
        ↓
Review selected build and listing
        ↓
Authorized App Store availability
        ↓
Fresh consumer install and first use
```

**Result:** Evidence is specific to the Apple platform and release. A working iOS release does not prove a macOS release.

### Apple Media Services (Apple Music, iTunes, Apple TV, DistroVid)

Resolve audio delivery to Apple Music or iTunes separately from music-video delivery. DistroVid is a distributor service, not an Apple service. Its documented Apple Music route does not establish film or television delivery to Apple TV. See [DistroVid's supported-service description](https://support.distrokid.com/hc/en-us/articles/4665419694995-What-is-DistroVid).

For an Apple TV film or television request, resolve a separately supported partner and delivery contract. **Result:** Verify the selected work and media type on the intended service; do not collapse all Apple media into one publishing effect.

## Audiomack (via DistroKid)

Prepare the selected audio release and resolve the destination artist identity and any account-specific connection required by the supported route.

**Result:** Preserve the distributor acknowledgment and separately verify the corresponding artist page and work where accessible.

## Beatport (via DistroKid)

Resolve release eligibility and the applicable optional distribution extra before activation. DistroKid's [Beatport guidance](https://support.distrokid.com/hc/en-us/articles/360015641853-Sending-Your-Electronic-Music-to-Beatport) describes an electronic-music route; a generic music release must not silently enable it or incur an extra.

**Result:** Verify the intended artist or label, track metadata, release, and store availability after provider processing.

## Boomplay (via DistroKid)

Use the selected audio route with the approved artist, work, artwork, and territory mapping. Resolve video as a separate supported operation when requested.

**Result:** Record the actual media type and destination availability rather than treating audio delivery as proof of video publication.

## Claro Música (via DistroKid)

Preserve the release's artist identity, localization, and intended territory scope through the distributor.

**Result:** Observe the eligible catalog and record the audience or territory checked. A catalog unavailable to the checking account is reported as unobserved, not automatically rejected.

## Deezer (via DistroKid)

Resolve the exact artist and release before delivery or correction. Keep contributor credits and identifiers tied to the approved release revision.

**Result:** The intended catalog page and supported playback route match the delivered work. Later metadata corrections remain traceable changes.

## DistroKid (Music & Video Aggregator)

Treat DistroKid as an intermediary with its own submission identity and downstream destinations. The operator chooses services, timing, territories where supported, and applicable extras; drbt records the resolved selection.

```text
One approved release
       ↓
DistroKid submission
       ├── Service A → Observed available
       ├── Service B → Processing
       ├── Service C → Additional action required
       └── Service D → Not selected
```

Resume or correct only the relevant destination work. Do not resubmit the entire catalog merely because one service remains pending. Assigned identifiers and uploaded master digests remain tied to their release record.

### DistroVid

Use the supported music-video route with approved video master, artwork, credits, and destination selection. Resolve current services from the [DistroVid documentation](https://support.distrokid.com/hc/en-us/articles/4665419694995-What-is-DistroVid) and actual account options.

**Result:** Track each video destination separately and verify the correct artist, video, and playback or catalog availability. Audio delivery is independent.

### MediaNet

Represent MediaNet as a delivery-network route when supported by the distributor, not as proof that every downstream service has a public product page.

**Result:** Preserve the intermediary's acknowledgment and identify which downstream outcomes can actually be observed. Do not invent storefront URLs to fill missing evidence.

### Store Maximizer / Shazam & Siri

Keep these responsibilities separate under the retained heading. Store Maximizer is an optional policy for delivery to newly added stores; its selected future scope and costs must be explicit. Shazam or Siri recognition is a discovery outcome requiring its own observation. See [Store Maximizer's description](https://support.distrokid.com/hc/en-us/articles/41282573186195-What-is-Store-Maximizer).

**Result:** Record optional-service activation separately from newly observed store delivery or recognition. A recorded opt-in does not prove recognition of a particular work.

## Epic Games

Resolve game distribution and digital-asset distribution as different product classes and provider records.

### Epic Games Store (Epic Developer Portal)

Prepare the selected game product, build, supported platforms, store presentation, and intended release channel through the current developer route. Preserve private verification and provider review before any authorized public release.

**Result:** Verify the exact store entry, consumer access, installation, and launch of the intended build. Developer portal access is only a prerequisite. Official reference: [Epic Games Store release management](https://dev.epicgames.com/docs/epic-games-store/publishing-tools/publishing-process/release-management).

### Fab (Unreal Engine / Digital Assets)

Resolve the actual asset or asset pack, supported formats, product description, previews, and license. A downloadable asset is not the same object as its product listing. Follow the supported [Fab publication route](https://dev.epicgames.com/documentation/fab/publishing-assets-for-sale-or-free-download-in-fab).

**Result:** Verify the published listing and the intended consumer download or import into a supported environment. A submitted listing remains pending until the provider's state supports publication.

## Google

Keep application release tracks, music delivery, and rights-management services separately identified.

### Google Play Console

Match the approved application record, Android bundle, package identity, listing, audience, and track. Verify installation through the supported test track selected for the release. Testing tracks and production are different releases under Google's [release workflow](https://support.google.com/googleplay/android-developer/answer/9859348?hl=en).

```text
Approved app bundle
        ↓
Internal test track
        ↓
Fresh install and first use
        ↓
Approved production rollout and provider processing
        ↓
Public listing + eligible consumer install
```

**Result:** Preserve the exact track, version, rollout state, territory, and observed device result.

### YouTube Music & YouTube Content ID (via DistroKid)

Separate delivery of music from enrollment in a rights-management service. Resolve the intended artist and work for YouTube Music. A Content ID request needs its own supported eligibility, rights, and opt-in decision under [DistroKid's Content ID route](https://support.distrokid.com/hc/en-us/articles/360013535314-What-is-YouTube-Content-ID).

**Result:** Record music availability independently from any Content ID enrollment or claim-management outcome. Do not infer one from the other or enable monetization extras through a generic store selection.

## iHeartRadio (via DistroKid)

Resolve the release and available destination route through the distributor. Preserve the specific artist, work, and catalog evidence the service exposes.

**Result:** Distinguish catalog delivery from separately selected programming or broadcast exposure. Report only the distribution result actually observed.

## JioSaavn (via DistroKid)

Preserve the destination's current naming and map it to the correct artist, release, and territory in the distribution record.

**Result:** Record the exact catalog entry and access context. Legacy provider naming must not create duplicate destination records.

## Joox (via DistroKid)

Resolve current account and territory availability, then route the selected audio release using its established identity.

**Result:** Retain delivery status and the actual regional catalog observation separately.

## KKBox (via DistroKid)

Resolve current account and territory support before exposing a delivery action. DistroKid's [regional-catalog guidance](https://support.distrokid.com/hc/en-us/articles/40475055020307-Region-Based-Music-Catalogues) mentions KKBOX; availability must still be checked for the actual release.

**Result:** Preserve regional evidence and avoid interpreting one location's search absence as universal non-delivery.

## Kuack Media Group (via DistroKid)

Represent the selected delivery-network route and its actual downstream visibility. Do not assume that the network name provides one universal consumer storefront.

**Result:** Record acknowledged delivery and any verified downstream catalog outcome under their own identities.

## MassiveMusic (via DistroKid)

Resolve the current destination and supported use of the selected work from the distributor's account-facing route. Match any requested rights or service options to the approved release.

**Result:** Preserve the destination acknowledgment and its actual meaning. Do not invent public playback or licensing outcomes that the provider has not established.

## Meta

Keep immersive application distribution separate from social-platform audio delivery.

### Meta Horizon Store (Meta Quest Developer Hub)

Resolve the application identity, supported device family, approved build, test audience, listing, and store release route. Prepare the presentation for the actual application experience and verify access from the intended device or supported test environment.

**Result:** Record the exact release channel, store availability, and consumer installation or first use. A developer upload alone does not close the route. Official reference: [Meta Horizon submission guidance](https://developers.meta.com/vr/resources/publish-submit/).

### Instagram & Facebook Audio Library (via DistroKid)

Resolve the selected recording and eligible social audio delivery route. Preserve the work's credits, rights-holder identity, and selected services.

**Result:** Observe the intended audio entry in each supported service separately. Availability in an audio library does not establish that a promotional post was published.

## Microsoft

Treat Microsoft Store, Visual Studio Marketplace, and Xbox as separate provider products with their own account, package, and release identities.

### Microsoft Store (Partner Center)

Prepare the approved application record, compatible package or supported distribution format, listing, audience, and release submission. Match the build to its actual device and architecture scope.

**Result:** Verify the intended Store entry and a fresh consumer access, installation, or launch route. Partner Center access and package submission remain separately recorded prerequisites. Official reference: [Microsoft application submission](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/create-app-submission).

### Visual Studio Marketplace

Resolve the exact publisher, extension name, version, supported host/runtime constraints, packaged contents, and license metadata. A packaged VSIX and a published Marketplace listing are distinct artifacts in the [VS Code publication workflow](https://code.visualstudio.com/api/working-with-extensions/publishing-extension).

```text
Approved extension package
            ↓
Exact publisher.extension identity
            ↓
Supported publication capability
            ↓
Marketplace listing observed
            ↓
Discovery in the intended host
            ↓
Fresh profile install → Meaningful first request
            ↓
Receipt for that host and release
```

Resolve the publisher, extension identifier, version, package, and intended registry record explicitly. Preserve any mapping between an evaluation package and its approved release identity; private installation and public listing retain their own evidence.

### Xbox (Partner Center)

Resolve the applicable Xbox publishing program, product record, platform entitlement, approved build, test channel, and release path. Partner Center participation alone does not establish every console publishing capability.

**Result:** Preserve certification or review state, store availability, and the intended console installation and launch result. Use the [official Xbox publishing overview](https://learn.microsoft.com/en-us/xbox/game-publishing/publishing-processes/managed-creators/overview) to resolve the applicable route.

## NetEase Cloud Music (via DistroKid)

Resolve the artist, release, supported destination, and territory scope through the selected distributor route.

**Result:** Record actual regional availability and identity matching without treating another service's delivery as evidence for NetEase.

## Nintendo

### Nintendo Developer Portal (Nintendo eShop)

Resolve the approved developer program and product access before preparing a build or store submission. Use the product's actual platform requirements and authorized test environment rather than assuming a general upload API.

**Result:** Track provider review, the intended eShop release, and consumer installation and launch separately. Official reference: [Nintendo's publishing process](https://developer.nintendo.com/the-process).

## Open VSX

### Open VSX Registry

Resolve the exact namespace, publisher authority, extension identity, license, version, and supported package. Publication here is separate from Visual Studio Marketplace. Follow the current [Open VSX publishing contract](https://github.com/eclipse-openvsx/openvsx/wiki/Publishing-Extensions).

**Result:** Verify the exact registry entry and installation through the selected consuming host. Registry presence does not establish compatibility with every agent coder that can access it.

## OpenAI

Resolve the actual reusable artifact and account-supported distribution surface. A GPT, an app, a connector, and a plugin are not interchangeable packages.

### GPT Store (ChatGPT Builder Profile)

Retain this destination for eligible existing or account-supported workflows. As checked for this 11/30/2026 rubric, OpenAI's [publishing guidance](https://help.openai.com/en/articles/8798878-sharing-and-publishing-gpts) states that personal accounts cannot create or publish new GPTs. Resolve current account and workspace availability before offering an action.

**Result:** Where an eligible route exists, verify the intended sharing audience, public identity, discoverability, and first conversation. A builder profile or private GPT link does not establish store publication. Account restrictions must not be treated as a recoverable upload failure.

### ChatGPT Apps / Connectors Directory

Resolve the current supported app, connector, or plugin route, required endpoint or package, account access, and review process. The [Apps SDK documentation](https://help.openai.com/en/articles/12515353-building-with-the-apps-sdk) establishes a build-and-test path; directory publication requires its own supported submission and result.

**Result:** Verify listing, consumer addition or connection, required auth, and a meaningful invocation in ChatGPT. A development connection is not public distribution. Record each surface's actual artifact identity instead of reusing a GPT identifier.

## Pandora (via DistroKid)

Prepare the selected release and map it to the intended artist and current delivery route. Preserve any provider processing or catalog-selection state as reported.

**Result:** Record observed catalog availability separately from delivery acknowledgment or any radio-programming outcome.

## Pretzel (via DistroKid)

Resolve the current opt-in and rights-clearance requirements before submission. DistroKid's [Pretzel/Twitch guidance](https://support.distrokid.com/hc/en-us/articles/360054541414-Getting-Your-Music-in-Twitch) describes additional participation steps.

**Result:** Distinguish submission, required clearance, and actual availability in the intended catalog. A pending clearance must remain visible.

## Qobuz (via DistroKid)

Prepare the approved master and accurate artist, contributor, and release metadata. Keep submitted format information attached to the release record.

**Result:** Verify the matching catalog entry and supported consumer access. Claims about a delivered audio format require destination evidence.

## Snapchat (via DistroKid)

Resolve the supported Snapchat Sounds route and its particular rights declaration, following [DistroKid's Snapchat guidance](https://support.distrokid.com/hc/en-us/articles/360063786913-Submitting-Your-Music-to-Snapchat).

**Result:** Record eligibility and submission separately from the observed sound's availability. Adding audio to a library does not authorize posting to a user's account.

## Sony PlayStation

### PlayStation Partners (PlayStation Store)

Resolve the approved partner, product, platform, build, test environment, and release process through the [PlayStation Partners](https://partners.playstation.net/) route. Treat private partner documentation and actual account access as requirements for any operational adapter.

**Result:** Track provider review, store release, installation, and launch for the selected product and audience. Do not infer console-publishing authority from a general Sony account.

## Spotify (via DistroKid)

Resolve the correct Spotify artist and approved recording or release through the audio distributor route. Distinguish catalog delivery from artist-profile administration and promotion.

**Result:** Verify the intended artist page, release identity, and availability within the observed territory. Video distribution uses a separately supported video route and its own evidence.

## Tencent (via DistroKid)

### QQ Music, Kugou, Kuwo, WeSing

Resolve each selected service as a downstream destination even when delivered through one distributor grouping. Preserve consistent artist, work, and territory mapping.

**Result:** Keep an individual status for each service. One observed catalog entry does not close all four destinations.

## TIDAL

### TIDAL Artist Home / Distributor Delivery (via DistroKid / DistroVid)

Keep artist-profile management, audio delivery, and music-video delivery separate. Resolve the supported distributor route for the selected media and preserve the intended artist identity.

**Result:** Verify the exact audio or video release and consumer availability. Access to an artist management surface is not itself a content-delivery capability.

## TikTok (via DistroKid)

### TikTok, CapCut, Luna

Resolve the selected recording and current service grouping through the distributor. Preserve the work's identity and intended territory or use where exposed by the supported route.

**Result:** Observe each selected service separately. Catalog delivery does not authorize creating or publishing social posts, and one app's available sound does not prove all grouped destinations.

## TouchTunes (via DistroKid)

The [TouchTunes route](https://support.distrokid.com/hc/en-us/articles/360041233514-Delivering-Your-Music-to-TouchTunes) supports submission with curated downstream inclusion. Prepare the approved work and applicable eligibility information.

**Result:** Report submitted, selected, and observed availability distinctly. A successful submission does not establish availability on every physical jukebox.

## Traxsource & Juno Download (via DistroKid)

Preserve the original catalog heading while resolving the services independently.

- **Traxsource:** Its [official partner guidance](https://traxsourcelabels.zendesk.com/hc/en-us/articles/360034668493-How-Can-I-Sell-My-Music-On-Traxsource) describes approved distribution partners. The DistroKid path is not established by that guidance. Resolve a confirmed eligible partner before presenting a delivery action.
- **Juno Download:** Retain as a historical destination. Its [farewell notice](https://wwwcdn.junodownload.com/images/bye_jd.html?facet%255Bbpmrange%255D%255B0%255D=3&laorder=title_down) establishes closure; it must not appear as an available new-release target in this catalog state.

**Result:** Historical records remain accessible. An unsupported or closed route is explained without losing the user's original library entry or silently substituting another service.

## Valve Steamworks

### Steamworks Partner Portal (Steam Store)

Resolve the approved app identity, build, depots and branch as applicable, store presentation, and release audience. Verify installation and launch through the branch and test audience selected for the release. Steam's [release process](https://partner.steamgames.com/doc/store/releasing?language=english) treats store presence and build readiness as separate work.

```text
Approved game + app record
           ↓
Upload selected build to private test branch
           ↓
Install and launch the intended build
           ↓
Resolve store presentation and provider review
           ↓
Authorized public release
           ↓
Verify store access + consumer install + launch
```

**Result:** A coming-soon page or an uploaded build is recorded accurately. Completion of distribution requires the intended audience's actual access to the approved playable release.

---

# Future Plans

Product development extends drbt's distribution, discoverability, recovery, and continuity capabilities while preserving its low-processing runtime and existing host surfaces.

**Provider and host coverage**

Extend reusable adapters for supported providers and hosts. Each adapter exposes the operations it can perform, the evidence it can observe, and the recovery it supports. Multi-destination distribution retains an independent outcome for every destination within one coherent request history.

**Presentation and discoverability**

Improve product-page and listing congruence, platform selection, installation guidance, and evidence for the actual consumer route. Support authorized observation of stale listings, broken links, inaccessible releases, and mismatched published versions. Use chronos when those observations require scheduling.

**Existing deployment systems**

Adopt eligible CI workflows, deployment controllers, and versioned target configurations through registered capabilities. Preserve exact revision identity, established authority, and external operation references so ordinary updates and recovery can complete without repeated setup.

**Self-distribution**

Apply the same distribution contract to drbt's own approved release: resolve its artifact and destination, apply existing authority, publish through eligible capabilities, and verify discovery, installation, and a meaningful operation. Keep the running publisher version distinguishable from the artifact being distributed.

**Continuity and rematerialization**

```text
Original drbt environment
            ↓
Preserve product mappings, release history, and pending work
            ↓
Verified durable account / artifact continuity
            ↓
New authorized environment
            ↓
Restore definitions and receipts
            ↓
Re-establish provider access and execution ownership
            ↓
Reconcile every pending destination operation
            ↓
Resume unresolved work without duplicate publication
```

Published products remain independent of the operator's open control panel. Preserve external operation references, including CI run identity and remote deployment state. A rematerialized instance reconciles existing work before deciding whether another external action is required.

**Reliable recovery**

Improve bounded autonomous recovery for the components each capability can actually restore. Verify the resulting release and retain the recovery evidence. Restore account access through the authorized connection mechanism; portable distribution artifacts carry no account secrets.

**Master Rubric outcome**

A contributor can understand what drbt is, what the operator and visitor should see, how each distribution path works, what drbt owns, and what evidence establishes the result. The operator receives a verified distribution outcome with an accessible receipt and supported recovery.

**DISTRIBUTION. DISCOVERABILITY.**
