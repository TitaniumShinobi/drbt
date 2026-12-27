import importlib.util, json, os, pathlib, tempfile, unittest
from unittest.mock import patch
from urllib.error import HTTPError
from io import BytesIO
import release
BASE={'GITHUB_REPOSITORY':'TitaniumShinobi/drbt','GITHUB_REF':'refs/heads/main','GITHUB_EVENT_NAME':'workflow_dispatch','GITHUB_RUN_ATTEMPT':'1','GITHUB_RUN_ID':'123'}

def rows(n=1): return json.dumps({'total_count':n,'workflow_runs':[{'id':123}]*n}).encode()
def missing(code=404, body=None): return HTTPError(release.OVSX,code,'error',{},BytesIO(json.dumps(body or {'error':'Extension not found: life-tech.drbt 0.4.5'}).encode()))
class Gate(unittest.TestCase):
    def test_exact_first_attempt(self):
        with patch.dict(os.environ,BASE,clear=True), patch('release.subprocess.check_output',return_value=rows()), patch('release.urlopen',side_effect=missing()): release.check_first_attempt()
    def test_refuse_second_run(self):
        with patch.dict(os.environ,BASE,clear=True), patch('release.subprocess.check_output',return_value=rows(2)), patch('release.urlopen') as u:
            with self.assertRaisesRegex(RuntimeError,'PRIOR_RUN'): release.check_first_attempt()
            u.assert_not_called()
    def test_wrong_ref_or_rerun(self):
        for key,val in [('GITHUB_REF','refs/heads/test'),('GITHUB_RUN_ATTEMPT','2'),('GITHUB_REPOSITORY','other/drbt')]:
            with patch.dict(os.environ,{**BASE,key:val},clear=True), patch('release.subprocess.check_output') as c:
                with self.assertRaises(RuntimeError): release.check_first_attempt()
                c.assert_not_called()
    def test_known_version(self):
        with patch.dict(os.environ,BASE,clear=True), patch('release.subprocess.check_output',return_value=rows()), patch('release.urlopen'):
            with self.assertRaisesRegex(RuntimeError,'EXACT_VERSION_EXISTS'): release.check_first_attempt()
    def test_other_http_failures(self):
        with patch.dict(os.environ,BASE,clear=True), patch('release.subprocess.check_output',return_value=rows()), patch('release.urlopen',side_effect=missing(403)):
            with self.assertRaisesRegex(RuntimeError,'EXACT_VERSION_NOT_ESTABLISHED'): release.check_first_attempt()
    def test_tampered_artifact(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'fake.vsix'; p.write_bytes(b'not approved')
            with self.assertRaisesRegex(RuntimeError,'VSIX_DIGEST_MISMATCH'): release.inspect(p)
if __name__=='__main__': unittest.main()
