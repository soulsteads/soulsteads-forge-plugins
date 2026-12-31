import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from scope_binding import bindings, check_scope  # noqa: E402

PLAN = 'a' * 40
FORGE = 'b' * 40
HOME = 'c' * 40
BINARY = 'd' * 64

def profile(declarations=None):
    return {'revision': PLAN, 'products': {'soulsteads-agent-forge': {'revision': FORGE, 'cases': ['FORGE-01']}, 'soulsteads-agent-home': {'revision': HOME, 'cases': ['HOME-01']}}, 'build_declarations': declarations or {}}

def record(case='FORGE-01', builds=None, **scope):
    return {'test_id': case, 'scope': {'builds': builds or {}, **scope}}

def decl(repo, rev, identity=BINARY):
    return {'product': repo, 'revision': rev, 'identity': identity}

class EvidenceProfile(unittest.TestCase):

    def test_current_source(self):
        check_scope(profile(), record(builds={'forge': FORGE}), PLAN)

    def test_stale_source(self):
        with self.assertRaisesRegex(ValueError, 'prepared profile'):
            check_scope(profile(), record(builds={'forge': HOME}), PLAN)

    def test_unrelated_product_correct_revision(self):
        with self.assertRaisesRegex(ValueError, 'this prepared product'):
            check_scope(profile(), record(builds={'home': HOME}), PLAN)

    def test_unknown_build(self):
        with self.assertRaisesRegex(ValueError, 'prepared profile'):
            check_scope(profile(), record(builds={'forge': FORGE, 'ambient': 'd' * 64}), PLAN)

    def test_valid_binary_declaration(self):
        p = profile({'forge': decl('soulsteads-agent-forge', FORGE)})
        check_scope(p, record(builds={'forge': BINARY}), PLAN)

    def test_stale_binary_declaration(self):
        p = profile({'forge': decl('soulsteads-agent-forge', HOME)})
        with self.assertRaisesRegex(ValueError, 'stale'):
            check_scope(p, record(builds={'forge': BINARY}), PLAN)

    def test_alias_wrong_product(self):
        p = profile({'forge': decl('soulsteads-agent-home', HOME)})
        with self.assertRaisesRegex(ValueError, 'different product'):
            check_scope(p, record(builds={'forge': BINARY}), PLAN)

    def test_known_alias_external_rejected(self):
        p = profile({'forge': decl(None, None)})
        with self.assertRaisesRegex(ValueError, 'different product'):
            check_scope(p, record(builds={'forge': BINARY}), PLAN)

    def test_external_only_not_product_evidence(self):
        p = profile({'browser': decl(None, None)})
        with self.assertRaisesRegex(ValueError, 'this prepared product'):
            check_scope(p, record(builds={'browser': BINARY}), PLAN)
        check_scope(p, record(builds={'forge': FORGE, 'browser': BINARY}), PLAN)

    def test_plan_revision_locked(self):
        check_scope(profile(), record('HARNESS-RUN-01', {'plan': PLAN}), PLAN)
        with self.assertRaisesRegex(ValueError, 'this prepared product'):
            check_scope(profile(), record(builds={'plan': PLAN}), PLAN)
        with self.assertRaisesRegex(ValueError, 'prepared build key'):
            bindings(profile({'plan': decl(None, None)}), PLAN)

    def test_pending_template(self):
        check_scope(profile(), record(builds={'forge': ''}), PLAN)

    def test_mutable_tag_rejected(self):
        with self.assertRaisesRegex(ValueError, 'pinned identity'):
            bindings(profile({'forge': decl('soulsteads-agent-forge', FORGE, 'latest')}), PLAN)

    def test_named_model_variant(self):
        p = profile({'model-runtime:qwen4': decl(None, None)})
        check_scope(p, record(builds={'forge': FORGE, 'model-runtime': BINARY}, model='qwen4'), PLAN)
        with self.assertRaisesRegex(ValueError, 'prepared profile'):
            check_scope(p, record(builds={'forge': FORGE, 'model-runtime': BINARY}, model='other'), PLAN)

    def test_profile_wrong_plan(self):
        p = profile()
        p['revision'] = HOME
        with self.assertRaisesRegex(ValueError, 'different plan'):
            check_scope(p, record(builds={'forge': FORGE}), PLAN)
if __name__ == '__main__':
    unittest.main(verbosity=2)
