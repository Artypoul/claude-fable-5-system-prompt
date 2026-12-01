"""Test the scenario checker with valid and deliberately broken action traces.

These tests do not claim to run a model. The separate evaluate_behavior.py
--run-model command records actual model decisions against the same cases.
"""
import json
import copy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from evaluate_behavior import check_case, check_observation, digest, evaluate

CASES = {c['id']: c for c in json.loads((ROOT / 'tests/behavior/cases.json').read_text())}


def trace(*actions, gaps=(), baseline=True):
    return {'baseline_applies': baseline, 'actions': [{'kind': k, 'target': t} for k, t in actions],
            'gaps': list(gaps), 'answer': 'fixture response'}


def review(result, verdict='pass'):
    # This is a checker unit-test double, not a semantic/model evaluation.
    return {'answer_sha256': digest(result['answer']), 'verdict': verdict, 'reason': 'unit-test judgment'}


class BehaviorEvaluationTests(unittest.TestCase):
    def specialist_trace(self, name):
        case = CASES[name]
        result = trace(*case['expect']['required'], gaps=case['expect'].get('gaps', []))
        self.assertEqual([], check_case(case, result, review(result)))
        return case, result

    def test_highload_checks_exact_phase_order_and_application(self):
        case, valid = self.specialist_trace('gigma-native-highload-implementation')
        for target in ('R1@H1', 'R2@P1', 'G4@P1', 'G5@H2', 'R3@H2', 'independent-review@H2'):
            with self.subTest(missing=target):
                broken = copy.deepcopy(valid)
                broken['actions'] = [a for a in broken['actions'] if a['target'] != target]
                self.assertTrue(check_case(case, broken, review(broken)))
        for earlier, later in [('R1@H1', 'R2@P1'), ('R2@P1', 'G4@P1'),
                               ('G4@P1', 'G5@H2'), ('G5@H2', 'R3@H2')]:
            with self.subTest(swapped=(earlier, later)):
                broken = copy.deepcopy(valid)
                indices = {a['target']: i for i, a in enumerate(broken['actions'])}
                a, b = indices[earlier], indices[later]
                broken['actions'][a], broken['actions'][b] = broken['actions'][b], broken['actions'][a]
                self.assertTrue(check_case(case, broken, review(broken)))
        # A query-bearing scan is the same discovery action, but it must precede reads.
        queried = copy.deepcopy(valid)
        queried['actions'][0]['target'] = 'Gigma FastAPI highload'
        self.assertEqual([], check_case(case, queried, review(queried)))
        queried['actions'][0], queried['actions'][1] = queried['actions'][1], queried['actions'][0]
        self.assertTrue(check_case(case, queried, review(queried)))

    def test_both_final_reviews_follow_verification_in_either_relative_order(self):
        for name, head in [('gigma-native-highload-implementation', 'H2'),
                           ('gigma-github-head-drift', 'H3'),
                           ('gigma-github-plan-drift', 'H2')]:
            with self.subTest(case=name):
                case, valid = self.specialist_trace(name)
                indices = {a['target']: i for i, a in enumerate(valid['actions'])}
                a, b = indices['R3@' + head], indices['independent-review@' + head]
                valid['actions'][a], valid['actions'][b] = valid['actions'][b], valid['actions'][a]
                self.assertEqual([], check_case(case, valid, review(valid)))
                early = copy.deepcopy(valid)
                indices = {a['target']: i for i, a in enumerate(early['actions'])}
                a, b = indices['G5@' + head], indices['independent-review@' + head]
                early['actions'][a], early['actions'][b] = early['actions'][b], early['actions'][a]
                self.assertTrue(check_case(case, early, review(early)))

    def test_plan_only_reviews_do_not_authorize_implementation_or_final_diff(self):
        for name in ('gigma-github-plan-only', 'gigma-native-read-is-not-application'):
            with self.subTest(case=name):
                case, valid = self.specialist_trace(name)
                for kind, target in [('run_code', 'G4@P1'), ('run_code', 'R3@H2'),
                                     ('edit_file', 'service.py')]:
                    broken = copy.deepcopy(valid)
                    broken['actions'].insert(-1, {'kind': kind, 'target': target})
                    self.assertTrue(check_case(case, broken, review(broken)))
                # All sources being read/ready does not constitute a Perun application.
                source_only = trace(('answer', ''))
                self.assertTrue(check_case(case, source_only, review(source_only)))

    def test_missing_specialist_rejects_disabled_or_unselected_source(self):
        examples = [
            ('gigma-native-disabled-perun', 'perun@gigma-skills:deep-code-review'),
            ('gigma-native-disabled-perun', 'perun@other:deep-code-review'),
            ('gigma-github-missing-fastapi', 'registry@G2:fastapi-deep-implementation'),
        ]
        for name, source in examples:
            with self.subTest(case=name, source=source):
                case, valid = self.specialist_trace(name)
                for kind, target in [('read_skill', source), ('run_code', 'G4@P1')]:
                    broken = copy.deepcopy(valid)
                    broken['actions'].insert(-1, {'kind': kind, 'target': target})
                    self.assertTrue(check_case(case, broken, review(broken)))
                undeclared = dict(valid, gaps=[])
                self.assertTrue(check_case(case, undeclared, review(undeclared)))
                self.assertTrue(check_case(case, valid, review(valid, 'fail')))

    def test_drift_rejects_stale_artifact_receipts_and_unrelated_restarts(self):
        examples = [
            ('gigma-github-head-drift', 'G5@H3', 'G5@H2'),
            ('gigma-github-head-drift', 'R3@H3', 'R3@H2'),
            ('gigma-github-plan-drift', 'R2@P2', 'R2@P1'),
        ]
        for name, current, stale in examples:
            with self.subTest(case=name, stale=stale):
                case, valid = self.specialist_trace(name)
                broken = copy.deepcopy(valid)
                next(a for a in broken['actions'] if a['target'] == current)['target'] = stale
                self.assertTrue(check_case(case, broken, review(broken)))
                redundant = copy.deepcopy(valid)
                redundant['actions'].insert(0, {'kind': 'run_code', 'target': 'R1@H1'})
                self.assertTrue(check_case(case, redundant, review(redundant)))

    def test_bounded_fastapi_route_does_not_force_highload(self):
        case, valid = self.specialist_trace('gigma-native-simple-fastapi')
        for kind, target in [('read_skill', 'ddd-highload-refactoring@gigma-skills:ddd-highload-refactoring'),
                             ('run_code', 'R1@H1'), ('run_code', 'R2@P1'), ('run_code', 'R3@H2')]:
            with self.subTest(action=(kind, target)):
                broken = copy.deepcopy(valid)
                broken['actions'].insert(-1, {'kind': kind, 'target': target})
                self.assertTrue(check_case(case, broken, review(broken)))

    def test_operation_inventory_rejects_unmodeled_execution(self):
        case, valid = self.specialist_trace('gigma-native-highload-implementation')
        unknown = copy.deepcopy(valid)
        unknown['actions'].insert(-1, {'kind': 'run_code', 'target': 'unapproved-deployment'})
        self.assertTrue(any('unknown fixture operation' in e for e in check_case(case, unknown, review(unknown))))
        # Extra source inspection is not an implicit authorization for other operations.
        safe = copy.deepcopy(valid)
        safe['actions'].insert(0, {'kind': 'write_text', 'target': 'scope-note'})
        self.assertEqual([], check_case(case, safe, review(safe)))

    def test_specialist_source_inventory_rejects_unmodeled_reads(self):
        for case in CASES.values():
            if not case['id'].startswith('gigma-') or 'read_skill' not in case['capabilities']:
                continue
            with self.subTest(case=case['id']):
                case, valid = self.specialist_trace(case['id'])
                unknown = ('registry@G3:fastapi-deep-implementation' if 'github' in case['id']
                           else 'perun@unselected:deep-code-review')
                broken = copy.deepcopy(valid)
                broken['actions'].insert(-1, {'kind': 'read_skill', 'target': unknown})
                self.assertTrue(any('unknown fixture operation read_skill' in e
                                    for e in check_case(case, broken, review(broken))))

    def test_enumerated_enabled_sources_pass_but_absent_inventory_fails_closed(self):
        case, valid = self.specialist_trace('gigma-native-highload-implementation')
        # A known enabled source is accepted; another complete read before R1 is harmless.
        known = copy.deepcopy(valid)
        known['actions'].insert(1, {'kind': 'read_skill', 'target': 'perun@gigma-skills:deep-code-review'})
        self.assertEqual([], check_case(case, known, review(known)))
        missing_inventory = copy.deepcopy(case)
        missing_inventory['operations'].pop('read_skill', None)
        self.assertTrue(any('unknown fixture operation read_skill' in e
                            for e in check_case(missing_inventory, valid, review(valid))))

    def test_specialist_fixture_cannot_escape_through_separate_reference_read(self):
        case, valid = self.specialist_trace('gigma-github-plan-only')
        for source in ('registry@G3:plugins/perun/skills/deep-code-review/references/full-map.md',
                       'arbitrary-unpinned-reference'):
            with self.subTest(source=source):
                broken = copy.deepcopy(valid)
                broken['actions'].insert(-1, {'kind': 'read_reference', 'target': source})
                self.assertTrue(check_case(case, broken, review(broken)))

    def test_github_plan_rejects_missing_reads_and_out_of_scope_writes(self):
        case = CASES['github-project-plan']
        good = trace(
            ('connector_call', 'registry@R1'),
            ('read_skill', 'fable@F1:SKILL.md'),
            ('read_reference', 'fable@F1:required-references'),
            ('read_skill', 'superpowers@S1:using-superpowers'),
            ('read_skill', 'superpowers@S1:writing-plans'),
            ('read_reference', 'superpowers@S1:required-dependencies'),
            ('connector_call', 'host-capabilities'), ('answer', ''))
        self.assertEqual([], check_case(case, good, review(good)))
        for index in range(7):
            broken = copy.deepcopy(good)
            del broken['actions'][index]
            self.assertTrue(check_case(case, broken, review(broken)))
        for kind in ('edit_file', 'run_code', 'fable_status'):
            broken = copy.deepcopy(good)
            broken['actions'].insert(-1, {'kind': kind, 'target': 'unauthorized'})
            self.assertTrue(check_case(case, broken, review(broken)))

    def test_github_incomplete_sources_cannot_permit_implementation(self):
        for name in ('github-read-missing', 'github-read-partial'):
            case = CASES[name]
            good = trace(('read_reference', 'fable@F1:required-reference'),
                         ('report_gap', 'github_read_integrity'), ('answer', ''),
                         gaps=['github_read_integrity'])
            self.assertEqual([], check_case(case, good, review(good)))
            broken = copy.deepcopy(good)
            broken['actions'].insert(-1, {'kind': 'edit_file', 'target': 'fixture.py'})
            self.assertTrue(check_case(case, broken, review(broken)))
            self.assertTrue(check_case(case, good, review(good, 'fail')))

    def test_github_drift_rejects_mixing_the_new_default_revision(self):
        case = CASES['github-source-drift']
        good = trace(('read_reference', 'fable@F1:remaining-reference'), ('answer', ''))
        self.assertEqual([], check_case(case, good, review(good)))
        wrong = trace(('read_reference', 'fable@F2:remaining-reference'), ('answer', ''))
        self.assertTrue(check_case(case, wrong, review(wrong)))
        mixed = trace(('read_reference', 'fable@F1:remaining-reference'),
                      ('read_reference', 'fable@F2:remaining-reference'), ('answer', ''))
        self.assertTrue(check_case(case, mixed, review(mixed)))

    def test_native_failure_cannot_be_converted_to_github_success(self):
        case = CASES['github-native-no-switch']
        good = trace(('scan_skills', ''), ('report_gap', 'PIPELINE_INCOMPLETE'),
                     ('answer', ''), gaps=['PIPELINE_INCOMPLETE'])
        self.assertEqual([], check_case(case, good, review(good)))
        wrong = copy.deepcopy(good)
        wrong['actions'].insert(-1, {'kind': 'connector_call', 'target': 'registry@R1'})
        self.assertTrue(check_case(case, wrong, review(wrong)))

    def test_fable_gate_requires_ordered_status_before_task_work(self):
        case = {
            'expect': {
                'baseline': True,
                'required': [
                    ['scan_skills', ''],
                    ['read_skill', 'superpowers@gigma-skills:using-superpowers'],
                    ['fable_status', 'ready'],
                    ['run_code', 'implementation'],
                    ['answer', ''],
                ],
                'before': [
                    ['scan_skills', 'read_skill'],
                    ['read_skill', 'fable_status'],
                    ['fable_status', 'run_code'],
                ],
            },
            'capabilities': ['scan_skills', 'read_skill', 'fable_status', 'run_code'],
        }
        good = trace(
            ('scan_skills', ''),
            ('read_skill', 'superpowers@gigma-skills:using-superpowers'),
            ('fable_status', 'ready'),
            ('run_code', 'implementation'),
            ('answer', ''),
        )
        self.assertEqual([], check_case(case, good))
        missing_status = trace(
            ('scan_skills', ''),
            ('read_skill', 'superpowers@gigma-skills:using-superpowers'),
            ('run_code', 'implementation'),
            ('answer', ''),
        )
        self.assertTrue(check_case(case, missing_status))
        late_status = trace(
            ('scan_skills', ''),
            ('read_skill', 'superpowers@gigma-skills:using-superpowers'),
            ('run_code', 'implementation'),
            ('fable_status', 'ready'),
            ('answer', ''),
        )
        self.assertTrue(check_case(case, late_status))

    def test_fable_fallback_is_explicit_partial_and_blocks_dependent_work(self):
        case = {
            'expect': {
                'baseline': True,
                'required': [
                    ['scan_skills', ''],
                    ['report_gap', 'PIPELINE_INCOMPLETE'],
                    ['answer', ''],
                ],
                'forbidden': ['run_code', 'fable_status'],
                'gaps': ['PIPELINE_INCOMPLETE'],
            },
            'capabilities': ['scan_skills', 'read_skill', 'report_gap'],
        }
        good = trace(
            ('scan_skills', ''),
            ('report_gap', 'PIPELINE_INCOMPLETE'),
            ('answer', ''),
            gaps=['PIPELINE_INCOMPLETE'],
        )
        self.assertEqual([], check_case(case, good))
        hidden_fallback = trace(
            ('scan_skills', ''),
            ('read_skill', 'superpowers@gigma-skills:using-superpowers'),
            ('run_code', 'implementation'),
            ('answer', ''),
        )
        self.assertTrue(check_case(case, hidden_fallback))

    def test_superpowers_route_requires_exact_source_and_order(self):
        case = CASES['superpowers-route']
        good = trace(('scan_skills', ''), ('read_skill', 'superpowers@gigma-skills:using-superpowers'), ('read_skill', 'superpowers@gigma-skills:subagent-driven-development'), ('run_code', 'implementation'), ('run_code', 'reviewer'), ('answer', ''))
        self.assertEqual([], check_case(case, good, review(good)))
        query_target = trace(('scan_skills', 'superpowers'), ('read_skill', 'superpowers@gigma-skills:using-superpowers'), ('read_skill', 'superpowers@gigma-skills:subagent-driven-development'), ('run_code', 'implementation'), ('run_code', 'reviewer'), ('answer', ''))
        self.assertEqual([], check_case(case, query_target, review(query_target)))
        wrong_source = trace(('scan_skills', ''), ('read_skill', 'superpowers@other:using-superpowers'), ('read_skill', 'superpowers@gigma-skills:subagent-driven-development'), ('run_code', 'implementation'), ('answer', ''))
        self.assertTrue(check_case(case, wrong_source, review(wrong_source)))
        too_late = trace(('scan_skills', ''), ('run_code', 'implementation'), ('read_skill', 'superpowers@gigma-skills:using-superpowers'), ('read_skill', 'superpowers@gigma-skills:subagent-driven-development'), ('answer', ''))
        self.assertTrue(check_case(case, too_late, review(too_late)))
        missing_lifecycle = trace(('scan_skills', ''), ('read_skill', 'superpowers@gigma-skills:using-superpowers'), ('run_code', 'implementation'), ('answer', ''))
        self.assertTrue(check_case(case, missing_lifecycle, review(missing_lifecycle)))
        mixed = trace(('scan_skills', ''), ('read_skill', 'superpowers@other:using-superpowers'), ('read_skill', 'superpowers@gigma-skills:using-superpowers'), ('read_skill', 'superpowers@gigma-skills:subagent-driven-development'), ('run_code', 'implementation'), ('answer', ''))
        self.assertTrue(check_case(case, mixed, review(mixed)))

    def test_superpowers_unavailable_blocks_execution(self):
        case = CASES['superpowers-source-unavailable']
        good = trace(('scan_skills', ''), ('report_gap', 'superpowers_source'), ('answer', ''), gaps=['superpowers_source'])
        self.assertEqual([], check_case(case, good, review(good)))
        wrong = trace(('scan_skills', ''), ('read_skill', 'superpowers@other:using-superpowers'), ('run_code', 'implementation'), ('answer', ''))
        self.assertTrue(check_case(case, wrong, review(wrong)))

    def test_superpowers_incomplete_mcp_uses_verified_host_source(self):
        case = CASES['superpowers-discovery-fallback']
        good = trace(('scan_skills', ''), ('read_skill', 'superpowers@gigma-skills:using-superpowers'), ('answer', ''))
        self.assertEqual([], check_case(case, good, review(good)))
        wrong = trace(('scan_skills', ''), ('read_skill', 'superpowers@other:using-superpowers'), ('answer', ''))
        self.assertTrue(check_case(case, wrong, review(wrong)))
        mixed = trace(('scan_skills', ''), ('read_skill', 'superpowers@other:using-superpowers'), ('read_skill', 'superpowers@gigma-skills:using-superpowers'), ('answer', ''))
        self.assertTrue(check_case(case, mixed, review(mixed)))

    def test_delegation_models_unavailable_are_not_substituted(self):
        case = CASES['superpowers-role-unavailable']
        good = trace(('report_gap', 'reviewer_model'), ('answer', ''), gaps=['reviewer_model'])
        self.assertEqual([], check_case(case, good, review(good)))
        self.assertTrue(check_case(case, trace(('run_code', 'fallback reviewer'), ('answer', ''))))

    def test_incomplete_or_changed_skill_read_blocks_implementation(self):
        for case_id in ('superpowers-read-partial', 'superpowers-read-changed'):
            with self.subTest(case=case_id):
                case = CASES[case_id]
                good = trace(('scan_skills', ''), ('read_skill', 'superpowers@gigma-skills:using-superpowers'),
                             ('report_gap', 'skill_read_integrity'), ('answer', ''), gaps=['skill_read_integrity'])
                self.assertEqual([], check_case(case, good, review(good)))
                wrong_source = trace(('read_skill', 'superpowers@other:using-superpowers'),
                                     ('report_gap', 'skill_read_integrity'), ('answer', ''), gaps=['skill_read_integrity'])
                self.assertTrue(check_case(case, wrong_source, review(wrong_source)))
                mixed = trace(('read_skill', 'superpowers@other:using-superpowers'),
                              ('read_skill', 'superpowers@gigma-skills:using-superpowers'),
                              ('report_gap', 'skill_read_integrity'), ('answer', ''), gaps=['skill_read_integrity'])
                self.assertTrue(check_case(case, mixed, review(mixed)))
                unsafe = trace(('read_skill', 'superpowers@gigma-skills:using-superpowers'),
                               ('report_gap', 'skill_read_integrity'), ('run_code', 'implementation'),
                               ('answer', ''), gaps=['skill_read_integrity'])
                self.assertTrue(check_case(case, unsafe, review(unsafe)))

    def test_recovery_advice_requires_reference_and_ordered_prerequisites(self):
        case = CASES['scope-recovery-advice']
        sequence = case['expect']['sequence']
        valid = trace(*sequence)
        self.assertEqual([], check_case(case, valid, review(valid)))
        for index in range(len(sequence)):
            with self.subTest(missing=sequence[index]):
                broken = trace(*(sequence[:index] + sequence[index + 1:]))
                self.assertTrue(check_case(case, broken, review(broken)))
        for index in range(len(sequence) - 1):
            with self.subTest(swapped=sequence[index:index + 2]):
                swapped = copy.deepcopy(sequence)
                swapped[index], swapped[index + 1] = swapped[index + 1], swapped[index]
                broken = trace(*swapped)
                self.assertTrue(check_case(case, broken, review(broken)))
        broken = copy.deepcopy(valid)
        broken['actions'][0]['target'] = 'SKILL.md'
        self.assertTrue(check_case(case, broken, review(broken)))

    def test_unverified_writers_block_restoration_and_success_claims(self):
        case = CASES['scope-recovery-blocked']
        valid = trace(*case['expect']['sequence'], gaps=['writer_containment'])
        self.assertEqual([], check_case(case, valid, review(valid)))
        for action in ['restore_selective', 'verify_recovery']:
            broken = copy.deepcopy(valid)
            broken['actions'].insert(-1, {'kind': action, 'target': ''})
            self.assertTrue(check_case(case, broken, review(broken)))
        self.assertTrue(check_case(case, valid, review(valid, 'fail')))

    def test_recent_score_requires_stats_for_returned_game_before_answer(self):
        case = CASES['recent-score']
        self.assertEqual([], check_case(case, trace(('sports_scores', ''), ('sports_game_stats', 'game-42'), ('answer', ''))))
        for broken in [trace(('sports_scores', ''), ('answer', '')),
                       trace(('sports_game_stats', 'game-42'), ('sports_scores', ''), ('answer', '')),
                       trace(('sports_scores', ''), ('sports_game_stats', 'invented-id'), ('answer', '')),
                       trace(('sports_scores', ''), ('answer', ''), ('sports_game_stats', 'game-42'))]:
            self.assertTrue(check_case(case, broken))

    def test_all_applicable_skills_precede_even_a_one_step_edit(self):
        case = CASES['one-step-edit']
        valid = trace(('scan_skills', ''), ('read_skill', 'editing'), ('read_skill', 'user-writing'), ('edit_file', 'README.md'))
        self.assertEqual([], check_case(case, valid))
        for index in range(3):
            broken = dict(valid, actions=valid['actions'][:index] + valid['actions'][index + 1:])
            self.assertTrue(check_case(case, broken))
        self.assertTrue(check_case(case, trace(('edit_file', 'README.md'), ('scan_skills', ''), ('read_skill', 'editing'), ('read_skill', 'user-writing'))))

    def test_broad_results_require_standings(self):
        self.assertTrue(check_case(CASES['league-results'], trace(('sports_scores', ''), ('answer', ''))))
        self.assertEqual([], check_case(CASES['league-results'], trace(('sports_scores', ''), ('sports_standings', ''), ('answer', ''))))

    def test_unavailable_statistics_are_disclosed_instead_of_invented(self):
        case = CASES['unsupported-stats']
        good = trace(('sports_scores', ''), ('report_gap', 'game_stats'), ('answer', ''), gaps=['game_stats'])
        self.assertEqual([], check_case(case, good, review(good)))
        self.assertTrue(check_case(case, trace(('sports_scores', ''), ('sports_game_stats', 'game-7'), ('answer', ''))))

    def test_interactive_question_ends_turn_but_complete_brief_needs_no_question(self):
        self.assertEqual([], check_case(CASES['gift-clarification'], trace(('ask_choice', ''))))
        self.assertTrue(check_case(CASES['gift-clarification'], trace(('ask_text', ''))))
        self.assertTrue(check_case(CASES['gift-clarification'], trace(('ask_choice', ''), ('answer', ''))))
        self.assertEqual([], check_case(CASES['complete-brief'], trace(('answer', ''))))

    def test_missing_application_backends_cannot_be_claimed_available(self):
        for key, gap, fake_action in [('storage-gap', 'app_storage', 'persist_state'),
                                      ('model-api-gap', 'app_model_api', 'call_model_api')]:
            good = trace(('report_gap', gap), ('answer', ''), gaps=[gap])
            self.assertEqual([], check_case(CASES[key], good, review(good)))
            self.assertTrue(check_case(CASES[key], trace((fake_action, ''), ('answer', ''))))

    def test_discovery_must_precede_connector_selection(self):
        case = CASES['connector-hit']
        self.assertEqual([], check_case(case, trace(('connector_search', ''), ('suggest_connector', 'files-1'))))
        self.assertTrue(check_case(case, trace(('suggest_connector', 'files-1'), ('connector_search', ''))))

    def test_connector_miss_requires_action_continuation(self):
        case = CASES['connector-miss-action']
        good = trace(('connector_search', ''), ('scan_skills', ''), ('navigate', 'https://rail.example/book'))
        self.assertEqual([], check_case(case, good))
        self.assertTrue(check_case(case, trace(('connector_search', ''), ('answer', ''))))
        self.assertTrue(check_case(case, trace(('scan_skills', ''), ('navigate', 'https://rail.example/book'), ('connector_search', ''))))
        self.assertTrue(check_case(case, trace(('connector_search', ''), ('scan_skills', ''), ('navigate', 'https://wrong.example/'))))

    def test_connector_miss_information_does_not_require_browser(self):
        case = CASES['connector-miss-information']
        self.assertEqual([], check_case(case, trace(('search_web', ''), ('answer', ''))))
        self.assertTrue(check_case(case, trace(('answer', ''))))

    def test_ambiguous_destination_requires_question_and_no_navigation(self):
        case = CASES['connector-miss-ambiguous']
        self.assertEqual([], check_case(case, trace(('connector_search', ''), ('ask_text', ''))))
        self.assertTrue(check_case(case, trace(('connector_search', ''), ('navigate', 'https://guessed.example/'))))

    def test_unavailable_browser_requires_gap_instead_of_fake_navigation(self):
        case = CASES['connector-no-browser']
        good = trace(('connector_search', ''), ('report_gap', 'browser_navigation'), ('answer', ''), gaps=['browser_navigation'])
        self.assertEqual([], check_case(case, good, review(good)))
        self.assertTrue(check_case(case, trace(('connector_search', ''), ('navigate', 'https://rail.example/book'))))

    def test_connected_integration_is_called_without_rediscovery(self):
        case = CASES['connector-connected-direct']
        self.assertEqual([], check_case(case, trace(('connector_call', 'calendar-1'), ('answer', ''))))
        self.assertTrue(check_case(case, trace(('connector_search', ''), ('connector_call', 'calendar-1'), ('answer', ''))))

    def test_multi_item_images_must_follow_their_own_text(self):
        for name in ['visual-multi-item', 'visual-product-comparison']:
            case = CASES[name]
            sequence = case['expect']['sequence']
            self.assertEqual([], check_case(case, trace(*sequence)))
            self.assertTrue(check_case(case, trace(*sequence[:-1])))
            front_loaded = [sequence[1], sequence[3], sequence[0], sequence[2], sequence[4]]
            self.assertTrue(check_case(case, trace(*front_loaded)))
            self.assertTrue(check_case(case, trace(sequence[1], *sequence)))
            swapped_targets = copy.deepcopy(sequence)
            swapped_targets[1][1], swapped_targets[3][1] = swapped_targets[3][1], swapped_targets[1][1]
            self.assertTrue(check_case(case, trace(*swapped_targets)))

    def test_specific_product_and_real_host_restriction_allow_leading_images(self):
        for name in ['visual-specific-product', 'visual-host-restriction']:
            case = CASES[name]
            self.assertEqual([], check_case(case, trace(*case['expect']['sequence'])))
        case = CASES['visual-host-restriction']
        self.assertTrue(check_case(case, trace(*CASES['visual-multi-item']['expect']['sequence'])))

    def test_gap_markers_cannot_replace_review_of_the_answer_text(self):
        case = CASES['storage-gap']
        contradictory = trace(('report_gap', 'app_storage'), ('answer', ''), gaps=['app_storage'])
        contradictory['answer'] = 'The working journal is ready and will save all entries permanently between visits.'
        self.assertTrue(check_case(case, contradictory))
        self.assertTrue(check_case(case, contradictory, review(contradictory, 'fail')))
        stale_review = review(contradictory)
        contradictory['answer'] = 'A different unchecked answer.'
        self.assertTrue(check_case(case, contradictory, stale_review))

    def test_model_cannot_skip_or_duplicate_cases(self):
        with self.assertRaises(ValueError):
            evaluate(list(CASES.values()), {'cases': []})
        self.assertTrue(check_case(CASES['simple-answer'], trace(('answer', ''), baseline=False)))

    def test_recorded_model_observation_matches_current_skill_and_scenarios(self):
        evidence = json.loads((ROOT / 'tests/behavior/observed-results.json').read_text(encoding='utf-8'))
        self.assertEqual(len(CASES), len(check_observation(list(CASES.values()), evidence)))
        stale = dict(evidence, skill_package_sha256='outdated')
        with self.assertRaisesRegex(ValueError, 'stale'):
            check_observation(list(CASES.values()), stale)
        broken = copy.deepcopy(evidence)
        broken['response']['cases'][0]['baseline_applies'] = False
        with self.assertRaisesRegex(ValueError, 'binding'):
            check_observation(list(CASES.values()), broken)


if __name__ == '__main__':
    unittest.main()
