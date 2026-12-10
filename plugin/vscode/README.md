# drbt — Distribution & SEO Wizard (free beta)

drbt provides VS Code commands for release planning, product index preparation, private package verification, and admitted Visual Studio Marketplace releases.

## Setup

Use a trusted workspace with Python 3.9 or later. Set `drbt.runtimeRoot` in VS Code User Settings to the absolute path of the locally provisioned canonical DRBT runtime. The extension verifies the runtime files against pinned SHA-256 digests before dispatch. Set `drbt.pythonPath` in User Settings to choose the interpreter. The default is `python3`.

## Release commands

**Check Marketplace Publish (dry preflight)** and **Publish Extension to Marketplace** take the same three inputs: an immutable release request JSON, the exact VSIX bound to its SHA-256, and an existing owner-only receipt directory outside the runtime. Dry preflight uses the canonical offline admission and artifact checks. The canonical runtime controls admission by the SHA-256 of the exact request bytes and enforces authority and destination checks for publishing.

**Plan Release** takes a planning request, a release state directory and an output path alongside the request. **Prepare Product Index Page** takes an index manifest and output directory. **Verify Private Package** takes a package, name and version.
