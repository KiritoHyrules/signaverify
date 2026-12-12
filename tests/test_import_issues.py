import json
import unittest
from unittest.mock import patch

from ops import import_issues


class ImportIssuesTests(unittest.TestCase):
    def run_import(self, target, *flags):
        with patch('sys.argv', ['import_issues.py', '--repo', target, *flags]):
            import_issues.main()

    @patch('builtins.print')
    @patch.object(import_issues, 'gh')
    def test_dry_run_never_calls_github(self, gh, _print):
        self.run_import('example/repo')
        gh.assert_not_called()

    @patch.object(import_issues, 'gh')
    def test_apply_rejects_unapproved_destination_before_github(self, gh):
        with self.assertRaises(SystemExit):
            self.run_import('example/repo', '--apply')
        gh.assert_not_called()

    @patch('builtins.print')
    @patch.object(import_issues, 'gh')
    def test_apply_accepts_only_public_canonical_target_with_main(self, gh, _print):
        cards = json.loads((import_issues.ROOT / 'ops/issues.json').read_text(encoding='utf-8'))
        existing = [{'title': f"[{c['id']}] {c['title']}", 'number': i}
                    for i, c in enumerate(cards, 1)]
        with patch.object(import_issues, 'body', side_effect=AssertionError('Existing issues must not be rewritten')):
            for visibility, default, accepted in [('PUBLIC', 'main', True), ('PRIVATE', 'main', False),
                                                   ('PUBLIC', 'trunk', False)]:
                with self.subTest(visibility=visibility, default=default):
                    gh.reset_mock()
                    gh.side_effect = [
                        json.dumps({'visibility': visibility, 'nameWithOwner': 'KiritoHyrules/signaverify',
                                    'defaultBranchRef': {'name': default}}),
                        json.dumps(existing), '[]',
                    ] + [''] * 12
                    if accepted:
                        self.run_import('KiritoHyrules/signaverify', '--apply')
                        self.assertFalse(any(c.args[:2] == ('issue', 'create') for c in gh.call_args_list))
                    else:
                        with self.assertRaises(SystemExit):
                            self.run_import('KiritoHyrules/signaverify', '--apply')
                        self.assertEqual(gh.call_count, 1)
