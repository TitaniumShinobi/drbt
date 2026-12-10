"""Host-only adapter for one immutable Marketplace update."""
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

REQUEST_SHA256 = "9d11f82d0822f2ba425a4085a0a2901e9aac0f1e6317a7020eee8148fd131a96"
ARTIFACT_SHA256 = "65607194c2065c07806247497267ea0a8556894f58eff5d9a2917763ef529798"
LISTING_ID = "2bb21012-3bd2-4cb9-96be-00cd0b7014b3"
CONNECTION = Path.home() / ".local/state/drbt/marketplace-connection"
OPERATIONS = ("submit_approved_release", "observe_public_listing")

def sha(value):
    return hashlib.sha256(value).hexdigest()


class MarketplaceHost:
    def __init__(self, release, request_path, vsix_path, policy, reader, unique_object,
                 verify_offer_signature, http, connect, *, expected_state=None):
        raw = reader(request_path, 65536)
        artifact = reader(vsix_path, release["MAX_VSIX"])
        if sha(raw) != REQUEST_SHA256 or sha(artifact) != ARTIFACT_SHA256:
            raise ValueError("MARKETPLACE_HOST_RELEASE_MISMATCH")
        request = json.loads(raw, object_pairs_hook=unique_object)
        if (request.get("schema"), request.get("publisher"), request.get("extension"),
            request.get("version"), request.get("channel"), request.get("visibility"),
            request.get("artifact_sha256")) != (
                "drbt.immutable-release/v1", "life-tech", "drbt", "0.1.1",
                "vs-marketplace", "public", ARTIFACT_SHA256):
            raise ValueError("MARKETPLACE_HOST_RELEASE_MISMATCH")
        policy = json.loads(json.dumps(policy), object_pairs_hook=unique_object)
        entry = policy["approvals"][REQUEST_SHA256]
        if (entry["operation"], entry["extension_id"], Path(entry["connection_dir"])) != (
                "update", LISTING_ID, CONNECTION):
            raise ValueError("MARKETPLACE_HOST_POLICY_MISMATCH")
        state = release["private_directory"](policy["state_dir"])
        if expected_state is not None and state != expected_state:
            raise ValueError("MARKETPLACE_HOST_STATE_MISMATCH")
        self._target = release["inspect_artifact"](artifact, request, unique_object)
        self._release = release
        self._request = request
        self._policy = policy
        self._args = SimpleNamespace(
            release_request=request_path, artifact=vsix_path, channel="vs-marketplace",
            visibility="public", dry_preflight=False, connected_readiness=False,
            reconcile_only=False,
        )
        self._inputs = {request_path: raw, vsix_path: artifact}
        self._unique_object = unique_object
        self._verify_offer_signature = verify_offer_signature
        self._http = http
        self._connect = connect

    def _bounded_input(self, path, byte_limit):
        data = self._inputs[path]
        if len(data) > byte_limit:
            raise ValueError("MARKETPLACE_HOST_INPUT_LIMIT")
        return data

    def observe_public_listing(self):
        record = {}
        def anonymous(url, **kwargs):
            if set(kwargs) - {"query", "package"}:
                raise ValueError("MARKETPLACE_HOST_NONPUBLIC_OBSERVATION")
            if not url.startswith("https://marketplace.visualstudio.com/_apis/public/gallery/"):
                raise ValueError("MARKETPLACE_HOST_NONPUBLIC_OBSERVATION")
            return self._http(url, **kwargs)
        self._release["readback"](anonymous, self._request, self._target, LISTING_ID, record)
        return self._observation(record)

    def _observation(self, record):
        return {
            "status": record["status"],
            "reason": record["reason"],
            "request_sha256": REQUEST_SHA256,
            "artifact_sha256": ARTIFACT_SHA256,
            "served_sha256": record.get("served_artifact_sha256"),
            "version": self._request["version"],
            "target": self._target,
        }

    def submit_approved_release(self, offer_bytes, detached_signature):
        # Called by the trusted orchestrator after validating the candidate.
        # Generated code does not supply these bytes or receive this object.
        self._verify_offer_signature(offer_bytes, detached_signature)
        offer = json.loads(offer_bytes, object_pairs_hook=self._unique_object)
        bound = offer.get("request", {})
        if (offer.get("schema") != "drbt.selfgrow.offer/v1"
                or offer.get("approval_eligible") is not True or offer.get("pending") != []
                or bound.get("request") != "vs-marketplace-publish"
                or bound.get("release_sha256") != REQUEST_SHA256
                or bound.get("artifact", {}).get("sha256") != ARTIFACT_SHA256
                or offer.get("scope", {}).get("marketplace_host_sha256") != sha(Path(__file__).read_bytes())):
            raise ValueError("MARKETPLACE_HOST_OFFER_SCOPE_MISMATCH")

        # Check for an already-served exact artifact before asking for write
        # authority. The durable claim inside run() covers concurrent attempts
        # and prevents redispatch after an uncertain provider result.
        public = self.observe_public_listing()
        if public["status"] == "PUBLIC_PACKAGE_VERIFIED":
            return {**public, "submissions": 0}
        if public["reason"] == "PUBLIC_PACKAGE_DIGEST_MISMATCH":
            return {**public, "submissions": 0}
        record = {"submissions": 0}
        self._release["run"](self._args, self._policy, record, self._bounded_input,
                             self._unique_object, http=self._http, connection=self._connect)
        return {**self._observation(record), "submissions": record["submissions"]}


def candidate_host_exchange(execute, directory, candidate, host, offer_bytes, signature, *, observe_only=False):
    """Exchange bounded JSON messages over the existing isolated runner."""
    request = {
        "schema": "drbt.selfgrow.marketplace-host/v1",
        "release": {
            "publisher": "life-tech", "extension": "drbt", "version": "0.1.1",
            "request_sha256": REQUEST_SHA256, "artifact_sha256": ARTIFACT_SHA256,
        },
    }
    def invoke(phase, operation, observation=None):
        message = {**request, "phase": phase, "available_operations": [operation]}
        if observation is not None:
            message["observation"] = observation
        input_bytes = (json.dumps(message, sort_keys=True, separators=(",", ":")) + "\n").encode()
        output = execute(directory, candidate, input_bytes)
        expected = (json.dumps({"operation": operation}, sort_keys=True,
                               separators=(",", ":")) + "\n").encode()
        if output != expected:
            raise ValueError("MARKETPLACE_HOST_GUEST_OPERATION_REFUSED")

    if observe_only:
        invoke("observe", "observe_public_listing")
        return {"submissions": 0}, host.observe_public_listing()

    invoke("submit", "submit_approved_release")
    submission = host.submit_approved_release(offer_bytes, signature)
    invoke("observe", "observe_public_listing", submission)
    return submission, host.observe_public_listing()
