#!/usr/bin/env python3
"""Publish only drbt's already verified v0.4.5 artifact to its own GitHub release."""
import hashlib, importlib.util, json, os, pathlib, subprocess, sys, tempfile, zipfile
ROOT = pathlib.Path(__file__).resolve().parents[2]
REPO = "TitaniumShinobi/drbt"
REPO_ID = 1490815970
SOURCE = "1545843df5ab844739e88566310c2762c19285e8"
TAG = "v0.4.5"
NAME = "drbt-0.4.5.vsix"
WORKFLOW = "drbt-github-release.yml"
SHA = "eec58bb8cd913b97d2d2e394880db1947cfe859c7e09c209e46ff3b835407329"
BASE = ROOT / "tools/openvsx-trusted-release/release.py"
spec = importlib.util.spec_from_file_location("approved_release", BASE)
approved = importlib.util.module_from_spec(spec)
spec.loader.exec_module(approved)

def require(condition, why):
    if not condition:
        raise RuntimeError(why)

def gh(*args):
    return subprocess.check_output(["gh", *args], cwd=ROOT)

def api(path, *args):
    return json.loads(gh("api", path, *args))

def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])

def verify_source(artifact):
    approved.inspect(artifact)
    require(hashlib.sha256(artifact.read_bytes()).hexdigest() == SHA, "ARTIFACT_MISMATCH")
    require(git("rev-parse", SOURCE).decode().strip() == SOURCE, "SOURCE_MISMATCH")
    subprocess.run(["git", "-C", str(ROOT), "merge-base", "--is-ancestor", SOURCE, "HEAD"], check=True)
    # Every packaged file must match the reviewed source commit, not a new build.
    names = {"readme.md":"README.md", "changelog.md":"CHANGELOG.md"}
    seen = set()
    with zipfile.ZipFile(artifact) as z:
        for name in z.namelist():
            if name in ("extension.vsixmanifest", "[Content_Types].xml"):
                continue
            require(name.startswith("extension/"), "UNEXPECTED_ARCHIVE_MEMBER")
            rel = name.removeprefix("extension/")
            require(rel and ".." not in pathlib.PurePosixPath(rel).parts, "MEMBER_PATH")
            file = "plugin/vscode/" + names.get(rel, rel)
            require(name not in seen and z.read(name) == git("show", SOURCE + ":" + file), "SOURCE_BYTES_MISMATCH:" + file)
            seen.add(name)
    require(len(seen) == 9, "MEMBER_COUNT")
    return {"identity":"life-tech.drbt@0.4.5", "source":SOURCE, "sha256":SHA, "source_members":len(seen)}

def preflight():
    require(os.environ.get("GITHUB_REPOSITORY") == REPO and os.environ.get("GITHUB_REF") == "refs/heads/main", "WRONG_WORKFLOW_TARGET")
    require(os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch" and os.environ.get("GITHUB_RUN_ATTEMPT") == "1", "NO_REPEAT_ATTEMPT")
    require(api("repos/"+REPO)["id"] == REPO_ID, "REPOSITORY_ID_MISMATCH")
    runs=api("repos/"+REPO+"/actions/workflows/"+WORKFLOW+"/runs?event=workflow_dispatch&per_page=100")
    require(runs["total_count"] == 1 and str(runs["workflow_runs"][0]["id"]) == os.environ.get("GITHUB_RUN_ID"), "PRIOR_RUN_RECONCILE_ONLY")
    releases = gh("api","--paginate","--slurp","repos/"+REPO+"/releases?per_page=100")
    require(not any(r["tag_name"] == TAG for page in json.loads(releases) for r in page), "PRIOR_RELEASE_RECONCILE_ONLY")
    require(not git("ls-remote","--tags","origin","refs/tags/"+TAG).strip(), "PRIOR_TAG_RECONCILE_ONLY")

def publish(artifact):
    preflight()
    # Draft is the durable claim. Existing tags or drafts stop subsequent attempts.
    draft=api("repos/"+REPO+"/releases","--method","POST","-f","tag_name="+TAG,"-f","target_commitish="+SOURCE,
              "-f","name=drbt v0.4.5 preview","-f","body=Verified preview. Exact VSIX already available through Visual Studio Marketplace and Open VSX. Adds the official icon and roadmap-aligned version; no runtime changes. Requires separately provisioned native runtime. Not stable v1.",
              "-F","draft=true","-F","prerelease=true")
    require(draft["draft"] and draft["prerelease"] and draft["tag_name"]==TAG and draft["target_commitish"]==SOURCE,"DRAFT_NOT_EXACT")
    release_id=int(draft["id"])
    print(json.dumps({"draft_created":True,"release_id":release_id}),flush=True)
    gh("release","upload",TAG,str(artifact),"--repo",REPO)
    listed=api("repos/"+REPO+"/releases/"+str(release_id)+"/assets")
    require(len(listed)==1 and listed[0]["name"]==NAME and listed[0]["size"]==artifact.stat().st_size,"ASSET_METADATA_MISMATCH")
    asset_id=int(listed[0]["id"])
    served=gh("api","-H","Accept: application/octet-stream","repos/"+REPO+"/releases/assets/"+str(asset_id))
    require(hashlib.sha256(served).hexdigest()==SHA,"DRAFT_ASSET_BYTES_MISMATCH")
    result=api("repos/"+REPO+"/releases/"+str(release_id),"--method","PATCH","-F","draft=false")
    require(not result["draft"] and result["prerelease"] and result["tag_name"]==TAG,"PUBLICATION_UNCONFIRMED")
    print(json.dumps({"published":True,"release_id":release_id,"asset_id":asset_id,"sha256":SHA}),flush=True)

def main():
    require(sys.argv[1:] in (["verify"],["publish"]), "UNSUPPORTED_COMMAND")
    with tempfile.TemporaryDirectory(prefix="drbt-exact-github-") as tmp:
        artifact=pathlib.Path(tmp)/NAME
        approved.verified_artifact(artifact)
        print(json.dumps(verify_source(artifact)),flush=True)
        if sys.argv[1]=="publish":
            publish(artifact)

if __name__ == "__main__":
    main()
