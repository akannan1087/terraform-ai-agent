import json
import subprocess
import unittest
from unittest.mock import patch
from terraform_tools import run_check, project_path

class ToolsTests(unittest.TestCase):
    def test_path_escape(self):
        with self.assertRaises(ValueError): project_path('../')
    def test_no_apply(self):
        with self.assertRaises(ValueError): run_check('security','apply')
    @patch('terraform_tools.shutil.which',return_value=None)
    def test_missing(self, _):
        self.assertEqual(run_check('security','security')['status'],'unavailable')
    @patch('terraform_tools.shutil.which',return_value='/mock/terraform')
    @patch('terraform_tools.subprocess.run')
    def test_validation(self, run, _):
        run.return_value=subprocess.CompletedProcess([],1,json.dumps({'valid':False,'diagnostics':[{'summary':'bad reference'}]}),'')
        result=run_check('validation','validation')
        self.assertFalse(result['valid'])
        self.assertEqual(result['status'],'completed')
        self.assertEqual(run.call_args.args[0],('terraform','validate','-json'))
        self.assertNotIn('OPENAI_API_KEY',run.call_args.kwargs['env'])
    @patch('terraform_tools.shutil.which',return_value='/mock/checkov')
    @patch('terraform_tools.subprocess.run')
    def test_scan_error(self, run, _):
        run.return_value=subprocess.CompletedProcess([],1,'not json','scanner failed')
        self.assertEqual(run_check('security','security')['status'],'error')
    @patch('terraform_tools.shutil.which',return_value='/mock/terraform')
    @patch('terraform_tools.subprocess.run')
    def test_format_read_only(self, run, _):
        run.return_value=subprocess.CompletedProcess([],3,'diff','')
        self.assertEqual(run_check('security','format')['exit_code'],3)
        self.assertIn('-check',run.call_args.args[0])

    @patch('terraform_tools.shutil.which',return_value='/mock/checkov')
    @patch('terraform_tools.subprocess.run')
    def test_security_unexpected_report(self, run, _):
        run.return_value=subprocess.CompletedProcess([],0,'{}','')
        self.assertEqual(run_check('security','security')['status'],'error')
    @patch('terraform_tools.shutil.which',return_value='/mock/tflint')
    @patch('terraform_tools.subprocess.run')
    def test_lint_missing_issues(self, run, _):
        run.return_value=subprocess.CompletedProcess([],0,'{}','')
        self.assertEqual(run_check('security','lint')['status'],'error')
    @patch('terraform_tools.shutil.which',return_value='/mock/terraform')
    @patch('terraform_tools.subprocess.run')
    def test_validation_unexpected_json(self, run, _):
        run.return_value=subprocess.CompletedProcess([],0,'[]','')
        self.assertEqual(run_check('validation','validation')['status'],'error')
    @patch('terraform_tools.shutil.which',return_value='/mock/tflint')
    @patch('terraform_tools.subprocess.run')
    def test_lint_findings(self, run, _):
        run.return_value=subprocess.CompletedProcess([],2,json.dumps({'issues':[{'rule':{'name':'terraform_unused_declarations'}}],'errors':[]}),'')
        self.assertEqual(run_check('validation','lint')['status'],'completed')
        self.assertEqual(len(run_check('validation','lint')['issues']),1)

if __name__=='__main__': unittest.main()
