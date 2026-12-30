import tempfile
import unittest
from pathlib import Path
from terraform_tools import tag_policy, project_path


class TagPolicyTests(unittest.TestCase):
    def check_tags(self, tags):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / 'main.tf').write_text(
                'resource "aws_s3_bucket" "demo" {\n'
                '  bucket = "training-only"\n' + tags + '\n}\n',
                encoding='utf-8',
            )
            result = tag_policy(path)
            self.assertEqual(result['status'], 'completed', result)
            self.assertEqual(result['resources_checked'], 1, result)
            return {f['missing_or_unverified'] for f in result['findings']}

    def test_missing_tags(self):
        self.assertEqual(self.check_tags(''), {'Owner', 'Environment'})

    def test_valid_tags(self):
        self.assertEqual(self.check_tags('  tags = { Owner = "team", Environment = "dev" }'), set())

    def test_empty_tag(self):
        self.assertEqual(self.check_tags('  tags = { Owner = " ", Environment = "dev" }'), {'Owner'})

    def test_dynamic_tag(self):
        self.assertEqual(self.check_tags('  tags = { Owner = var.owner, Environment = "dev" }'), {'Owner'})

    def test_security_sample(self):
        result = tag_policy(project_path('security'))
        self.assertEqual(result['status'], 'completed', result)
        self.assertEqual(result['resources_checked'], 3, result)
        self.assertEqual(len(result['findings']), 6, result)

    def test_validation_sample(self):
        result = tag_policy(project_path('validation'))
        self.assertEqual(result['status'], 'not_applicable', result)


if __name__ == '__main__':
    unittest.main()
