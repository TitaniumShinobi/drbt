![drbt, a LIFE Technology AI Wizard](assets/drbt-banner.png)

# drbt

**From Launch to Discovery 🚀**

drbt is LIFE Technology’s free distribution and SEO Wizard. It helps publishers prepare software for distribution, verify the exact package, and keep a record of what reached each destination.

## Get drbt

- [Product page and quick start](https://life.thewreck.org/plugins/drbt/)
- [Install from the Visual Studio Marketplace](https://marketplace.visualstudio.com/items?itemName=life-tech.drbt)
- [Install from Open VSX](https://open-vsx.org/extension/life-tech/drbt)
- [Historical GitHub v0.1.1 prerelease VSIX](https://github.com/TitaniumShinobi/drbt/releases/tag/v0.1.1)

The verified v0.4.5 preview is available on the Visual Studio Marketplace and Open VSX. The GitHub prerelease above is the historical v0.1.1 package, not an equivalent v0.4.5 release. The VS Code extension requires a separately provisioned native runtime; this is not a stable v1 release.

## Technical reference

See the [product contract](DRBT.md), [roadmap](ROADMAP.md), and [license](LICENSE). The public source excludes private publisher policy, credentials, and historical signed state.

<details>
<summary>Native runtime and local verification reference</summary>

This public source copy includes the VS Code adapter and distributable native runtime. It excludes host-specific maintainer fixtures, policy, broker custody and historical signed state.

The private package verification and product index commands reuse bounded, local verification logic. The public source contains no admitted private package or preview policy. These commands require an operator-provisioned runtime with its own reviewed policy. A public checkout grants no access to historical private fixtures or receipts.

## Local VSIX inventory selfGrow

`tools/scripts/drbt task vsix-inventory` resolves the defined inventory capability and writes a local offer while its realization is absent. Supply a reviewed VSIX and its independently known SHA-256 with `--artifact PATH --artifact-sha256 HASH`. The offer records any missing prerequisites. The inventory contract lives in `config/selfgrow-map.json`.

The local administrator provisions an Ed25519 public key at `/usr/local/etc/drbt/selfgrow-owner.pub` and an executable CLI broker at `/usr/local/libexec/drbt-selfgrow-cli-broker`. The broker must enforce an eligible CLI policy bound to its provisioned bytes, invoke that CLI, and attest to the CLI identity and executable SHA-256. drbt invokes the protected executable directly with a minimal environment. The broker and eligible CLI configuration require external provisioning. Candidate execution requires an independently qualified protected executor. The staged executor seam is inactive until its executable and execution-policy digests are pinned.

The broker reads one `drbt.selfgrow.cli-broker-request/v1` JSON object from stdin with `schema`, `offer_sha256`, `capability`, and `deliverable`. It receives no archive bytes or approval signature. On success it writes one `drbt.selfgrow.cli-broker-response/v1` object to stdout with `schema`, the echoed `offer_sha256`, `cli_id`, `cli_sha256`, `candidate_sha256`, and the UTF-8 Python source in `candidate`. drbt checks the offer and candidate digests and records that provenance with the broker digest. The CLI identity is a trusted broker attestation.

The owner can sign an eligible saved offer with `ssh-keygen -Y sign -n drbt-selfgrow-v1 -f OWNER_PRIVATE_KEY OFFER_PATH`. Resume the same task and reviewed artifact with `--offer-sha256 OFFER_HASH --approval OFFER_SIGNATURE`. After checking the signature, drbt stages the candidate and runs product-owned probes. It then compares the original task's output against an independently derived inventory of the pinned archive. If that step fails, the candidate stays validated and registration remains incomplete. Every subsequent dispatch of a registered candidate also compares the full report to the independent archive inventory. `tools/scripts/drbt task vsix-inventory --revoke` offers signed revocation through the same signature namespace and flags.

Local offers, registry state and successful execution receipts live under `evidence/selfgrow/`. The state directory trusts the local drbt account and filesystem.

</details>

[LIFE Technology](https://life.thewreck.org/)
