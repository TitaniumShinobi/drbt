import hashlib, importlib.util, json, os, pathlib, tempfile, unittest
from unittest.mock import patch
spec=importlib.util.spec_from_file_location("release",pathlib.Path(__file__).with_name("release.py"))
r=importlib.util.module_from_spec(spec); spec.loader.exec_module(r)
ENV={"GITHUB_REPOSITORY":r.REPO,"GITHUB_REF":"refs/heads/main","GITHUB_EVENT_NAME":"workflow_dispatch","GITHUB_RUN_ATTEMPT":"1","GITHUB_RUN_ID":"8"}
class ReleaseTests(unittest.TestCase):
    def guard(self, runs=1, releases=None, tag=b"", repo=r.REPO_ID, env=ENV):
        with patch.dict(os.environ,env,clear=True), patch.object(r,"api",side_effect=[{"id":repo},{"total_count":runs,"workflow_runs":[{"id":8}]}]), patch.object(r,"gh",return_value=json.dumps([releases or []]).encode()), patch.object(r,"git",return_value=tag):
            r.preflight()
    def test_preflight(self): self.guard()
    def test_wrong_repo(self):
        with self.assertRaisesRegex(RuntimeError,"REPOSITORY_ID"): self.guard(repo=1)
    def test_previous_run(self):
        with self.assertRaisesRegex(RuntimeError,"PRIOR_RUN"): self.guard(runs=2)
    def test_previous_release(self):
        with self.assertRaisesRegex(RuntimeError,"PRIOR_RELEASE"): self.guard(releases=[{"tag_name":r.TAG}])
    def test_previous_tag(self):
        with self.assertRaisesRegex(RuntimeError,"PRIOR_TAG"): self.guard(tag=b"exists")
    def test_rerun(self):
        with self.assertRaisesRegex(RuntimeError,"NO_REPEAT"): self.guard(env=dict(ENV,GITHUB_RUN_ATTEMPT="2"))
    def test_effects(self):
        b=b"exact-fixture";sha=hashlib.sha256(b).hexdigest()
        draft={"draft":True,"prerelease":True,"tag_name":r.TAG,"target_commitish":r.SOURCE,"id":17}
        final=dict(draft,draft=False); assets=[{"name":r.NAME,"size":len(b),"id":22}]
        with tempfile.TemporaryDirectory() as tmp:
            p=pathlib.Path(tmp)/r.NAME;p.write_bytes(b)
            for body, expect in [(b,True),(b"wrong",False)]:
                with patch.object(r,"preflight"), patch.object(r,"SHA",sha), patch.object(r,"api",side_effect=[draft,assets,final]) as api, patch.object(r,"gh",side_effect=[b"",body]) as gh:
                    if expect:r.publish(p)
                    else:
                        with self.assertRaisesRegex(RuntimeError,"DRAFT_ASSET_BYTES_MISMATCH"):r.publish(p)
                    self.assertEqual(api.call_count,3 if expect else 2)
                    self.assertEqual(gh.call_count,2)
                    self.assertIn("POST",api.call_args_list[0].args)
                    self.assertEqual(gh.call_args_list[0].args[:2],("release","upload"))
                    if expect:self.assertIn("PATCH",api.call_args_list[-1].args)
if __name__=="__main__": unittest.main()
