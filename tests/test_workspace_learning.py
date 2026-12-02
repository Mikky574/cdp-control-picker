"""Learning bundle contracts use local fixtures; no browser/model execution."""
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from workspace import Workspace, WorkspaceError, page_identity, learning_task_intent


class WorkspaceLearningTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='picker-learning-bundle-')
        self.root = Path(self.temporary.name) / 'workspace'
        self.page_skill = self.root / '.capture-kit' / 'cdp-page-contract' / 'SKILL.md'
        self.learning_skill = self.page_skill.parent.parent / 'cdp-learn-and-verify' / 'SKILL.md'
        self.runtime_skill = self.page_skill.parent.parent / 'cdp-browser-runtime' / 'SKILL.md'
        for path in (self.page_skill, self.learning_skill, self.runtime_skill):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('# Local fixture instructions\n', encoding='utf-8')
        self.workspace = Workspace(self.root, skill_path=self.page_skill)
        self.url = 'https://example.test/orders?privateRecord=QUERY_SENTINEL#details'
        self.records = []
        for capture_id, label in (('cap-input', '编号输入'), ('cap-search', '查询按钮')):
            self.records.append(self.workspace.save_capture({
                'captureId': capture_id,
                'page': {'url': self.url, 'targetId': 'historical-target-before-browser-restart'},
                'control': {'tagName': 'button', 'selectors': [{'strategy': 'css', 'value': '#' + capture_id}]},
                'annotation': {'name': label, 'description': '功能：' + label, 'allowedActions': ['read']}}))
        self.connection = {'endpoint': 'http://localhost:19333/', 'targetId': 'current-selected-target'}
        self.runtime = [r'C:\Fixture Install\Picker.exe']

    def tearDown(self):
        self.temporary.cleanup()

    def export(self, **changes):
        options = {'intent': 'learn-and-verify', 'connection': self.connection,
                   'runtime_command': self.runtime}
        options.update(changes)
        return self.workspace.export_page_bundle(self.url, **options)

    def test_learning_uses_actual_endpoint_target_and_hashes_full_url_without_query_leak(self):
        bundle = self.export()
        payload = json.loads(Path(bundle['bundlePath']).read_text(encoding='utf-8'))
        self.assertEqual(payload['taskIntent'], learning_task_intent())
        self.assertEqual(payload['taskIntent']['learningPlan'], 'frontend-then-backend-v1')
        self.assertEqual(payload['connection'], {
            'endpoint': 'http://localhost:19333', 'targetId': 'current-selected-target',
            'page': page_identity(self.url), 'initialUrlSha256': hashlib.sha256(self.url.encode('utf-8')).hexdigest()})
        self.assertNotEqual(payload['connection']['initialUrlSha256'],
                            hashlib.sha256(page_identity(self.url)['url'].encode('utf-8')).hexdigest())
        self.assertNotIn('9222', payload['connection']['endpoint'])
        self.assertEqual(payload['captures'][0]['capture']['page']['targetId'],
                         'historical-target-before-browser-restart')
        for path in Path(bundle['directory']).rglob('*'):
            if path.is_file():
                self.assertNotIn('QUERY_SENTINEL', path.read_text(encoding='utf-8'))
                self.assertNotIn('privateRecord=', path.read_text(encoding='utf-8'))
        self.assertEqual(payload['runtime'], {'command': self.runtime,
                                             'requestFlag': '--cdp-task', 'outputFlag': '--output',
                                             'pageRecovery': 'ensure-page',
                                             'researchOperations': ['ensure-page', 'discover-controls'],
                                             'networkOperations': ['observe-network', 'query-json']})

    def test_learning_context_links_both_skills_and_real_output_directory(self):
        bundle = self.export()
        directory = Path(bundle['directory'])
        payload = json.loads(Path(bundle['bundlePath']).read_text(encoding='utf-8'))
        context = Path(bundle['contextPath']).read_text(encoding='utf-8')
        self.assertEqual(Path(bundle['taskPath']).read_text(encoding='utf-8'), context)
        links = re.findall(r'\[[^\]]*\]\(([^)]+)\)', context)
        resolved = {(directory / link).resolve() for link in links}
        self.assertTrue(all(path.is_file() for path in resolved))
        self.assertIn(self.page_skill.resolve(), resolved)
        self.assertIn(self.learning_skill.resolve(), resolved)
        self.assertIn(self.runtime_skill.resolve(), resolved)
        self.assertIn(Path(bundle['bundlePath']).resolve(), resolved)
        self.assertEqual(payload['learning']['directory'], 'learning')
        self.assertEqual((directory / payload['learning']['skillRef']).resolve(), self.learning_skill.resolve())
        self.assertEqual((directory / payload['learning']['runtimeSkillRef']).resolve(), self.runtime_skill.resolve())
        self.assertEqual(payload['learning']['phases'], ['frontend', 'backend'])
        self.assertEqual(payload['learning']['recording'], 'minimal-deltas')
        self.assertNotIn('generation', payload)
        self.assertIn((directory / payload['learning']['inputRef']).resolve(), resolved)
        self.assertTrue((directory / 'learning').is_dir())
        self.assertEqual(list((directory / 'learning').iterdir()), [])
        self.assertLess(context.index('`ensure-page`'), context.index('`inspect`'))
        self.assertIn('learning/', context)
        self.assertLess(len(context.encode('utf-8')), 2048,
                        'The context should link execution/learning instructions instead of repeating them')
        for record in self.records:
            self.assertNotIn(record['annotation']['description'], context)
        small = json.loads((directory / payload['learning']['inputRef']).read_text(encoding='utf-8'))
        self.assertEqual(small['taskIntent'], learning_task_intent())
        self.assertEqual(small['learning'], payload['learning'])
        self.assertEqual((directory / small['bundleRef']).resolve(), Path(bundle['bundlePath']).resolve())
        self.assertNotIn('简短确认收到后等待', context)
        self.assertNotIn('本次不连接网站', context)
        self.assertIn('学习并实际验证', bundle['shortTask'])
        self.assertLess(bundle['shortTask'].index('ensure-page'), bundle['shortTask'].index('inspect'))

    def test_capture_without_action_selection_keeps_selectors_in_learning_bundle(self):
        record = self.workspace.save_capture({
            'captureId': 'cap-new',
            'page': {'url': self.url},
            'control': {'tagName': 'input', 'selectors': [
                {'strategy': 'css', 'value': '#unique-order', 'matchCount': 1},
                {'strategy': 'css', 'value': 'input', 'matchCount': 2},
            ]},
            'annotation': {'name': '订单号', 'description': '填写订单号'},
        })
        bundle = self.export()
        payload = json.loads(Path(bundle['bundlePath']).read_text(encoding='utf-8'))
        captures = {entry['captureId']: entry['capture'] for entry in payload['captures']}
        self.assertNotIn('allowedActions', self.workspace.load_capture(record['captureId'])['annotation'])
        self.assertNotIn('allowedActions', captures['cap-new']['annotation'])
        self.assertEqual(captures['cap-new']['control']['selectors'], record['control']['selectors'])
        self.assertEqual(captures['cap-input']['annotation']['allowedActions'], ['read'])

    def test_service_delivery_skill_is_discoverable_without_changing_task_intent(self):
        delivery = self.page_skill.parent.parent / 'cdp-service-delivery' / 'SKILL.md'
        delivery.parent.mkdir()
        delivery.write_text('# Independent service delivery\n', encoding='utf-8')
        bundle = self.export()
        directory = Path(bundle['directory'])
        lightweight = json.loads((directory / 'learning-input.json').read_text(encoding='utf-8'))
        payload = json.loads(Path(bundle['bundlePath']).read_text(encoding='utf-8'))
        self.assertEqual(lightweight['taskIntent'], learning_task_intent())
        self.assertEqual(lightweight['learning'], payload['learning'])
        self.assertEqual((directory / lightweight['learning']['serviceDeliverySkillRef']).resolve(), delivery.resolve())
        self.assertEqual(lightweight['runtime']['command'], self.runtime)
        self.assertEqual(lightweight['runtime']['serviceLibraryFlag'], '--service-library')
        self.assertNotIn('serviceDeliverySkillRef', Path(bundle['contextPath']).read_text(encoding='utf-8'))

    def test_export_keeps_original_capture_evidence_and_unverified_sequence(self):
        before = {Path(record['capturePath']): Path(record['capturePath']).read_bytes()
                  for record in self.records}
        self.workspace.set_page_sequence(self.url, ['cap-search', 'cap-input'], ordered=True)
        bundle = self.export()
        payload = json.loads(Path(bundle['bundlePath']).read_text(encoding='utf-8'))
        self.assertEqual([entry['captureId'] for entry in payload['captures']], ['cap-search', 'cap-input'])
        self.assertTrue(payload['sequence']['ordered'])
        self.assertFalse(payload['sequence']['executionValidated'])
        for path, data in before.items():
            self.assertEqual(path.read_bytes(), data)
        self.assertEqual(payload['captures'][0]['source']['sha256'],
                         hashlib.sha256(before[Path(self.records[1]['capturePath'])]).hexdigest())

    def test_small_input_omits_bulk_evidence_and_limits_locator_candidates(self):
        self.workspace.save_capture({
            'captureId': 'cap-heavy', 'page': {'url': self.url},
            'control': {'tagName': 'button', 'text': 'BULK_TEXT ' * 100,
                        'ancestors': [{'tagName': 'div', 'text': 'BULK_ANCESTOR'}] * 10,
                        'attributes': {'class': 'BULK_CLASS ' * 80},
                        'bounds': {'x': 20, 'y': 30, 'width': 50, 'height': 60},
                        'selectors': [{'strategy': 'css', 'value': 'button', 'matchCount': 3},
                                      {'strategy': 'css', 'value': '#specific', 'matchCount': 1},
                                      {'strategy': 'css', 'value': 'body > button', 'matchCount': 3}]},
            'annotation': {'name': '测试按钮', 'description': '测试确定性定位',
                           'preconditions': '结果区已加载', 'expectedResult': '显示结果'}})
        bundle = self.export()
        directory = Path(bundle['directory'])
        payload = json.loads(Path(bundle['bundlePath']).read_text(encoding='utf-8'))
        small_path = directory / payload['learning']['inputRef']
        small_text = small_path.read_text(encoding='utf-8')
        small = json.loads(small_text)
        control = next(item for item in small['controls'] if item['captureId'] == 'cap-heavy')
        self.assertEqual(control['locators'][0]['value'], '#specific')
        self.assertEqual(len(control['locators']), 2)
        self.assertEqual(control['locationStatus'], 'unverified')
        self.assertEqual(control['annotation']['expectedResult'], '显示结果')
        for omitted in ('BULK_TEXT', 'BULK_ANCESTOR', 'BULK_CLASS', 'bounds', 'allowedActions', 'source'):
            self.assertNotIn(omitted, small_text)
        self.assertLess(len(small_path.read_bytes()), len(Path(bundle['bundlePath']).read_bytes()))
        self.assertFalse(small['sequence']['ordered'])
        self.assertEqual(small['bundleRef'], 'page-bundle.json')
        self.assertIn('BULK_ANCESTOR', Path(bundle['bundlePath']).read_text(encoding='utf-8'))

    def test_role_scope_survives_storage_full_snapshot_and_lightweight_runtime_preference(self):
        scoped = {'strategy': 'role', 'role': 'link', 'name': '2',
                  'scope': '#pagination a', 'matchCount': 1}
        record = self.workspace.save_capture({
            'captureId': 'cap-page-two', 'page': {'url': self.url},
            'control': {'tagName': 'a',
                        'selectors': [{'strategy': 'css', 'value': '#pagination a[aria-label="第2页"]'}],
                        'locatorCandidates': [scoped]},
            'annotation': {'name': '第二页', 'description': '读取当前筛选条件的第二页'}})
        stored = self.workspace.load_capture(record['captureId'])
        self.assertEqual(stored['control']['locatorCandidates'], [scoped])
        raw_path = Path(record['capturePath'])
        before = raw_path.read_bytes()
        bundle = self.export()
        payload = json.loads(Path(bundle['bundlePath']).read_text(encoding='utf-8'))
        snapshot = next(item['capture'] for item in payload['captures'] if item['captureId'] == record['captureId'])
        self.assertEqual(snapshot['control']['locatorCandidates'], [scoped])
        small = json.loads((Path(bundle['directory']) / payload['learning']['inputRef']).read_text(encoding='utf-8'))
        lightweight = next(item for item in small['controls'] if item['captureId'] == record['captureId'])
        self.assertEqual(lightweight['locators'], [{key: value for key, value in scoped.items() if key != 'matchCount'}])
        self.assertEqual(lightweight['locationStatus'], 'unverified')
        self.assertNotEqual(lightweight['locators'], snapshot['control']['selectors'])
        self.assertEqual(raw_path.read_bytes(), before)

    def test_invalid_role_scope_drops_whole_candidate_instead_of_broadening_to_page(self):
        safe = {'strategy': 'role', 'role': 'link', 'name': '下一页', 'scope': '#pagination a'}
        for index, scope in enumerate((None, 42, True, '', '[value="PRIVATE_SCOPE_SENTINEL"]',
                                       'Bearer PRIVATE_SCOPE_SENTINEL')):
            with self.subTest(scope=scope):
                capture_id = f'cap-invalid-scope-{index}'
                self.workspace.save_capture({
                    'captureId': capture_id, 'page': {'url': self.url},
                    'control': {'tagName': 'a', 'locatorCandidates': [
                        {'strategy': 'role', 'role': 'link', 'name': '2', 'scope': scope}, safe]},
                    'annotation': {'name': '分页', 'description': '限定分页区域中的链接'}})
                self.assertEqual(self.workspace.load_capture(capture_id)['control']['locatorCandidates'], [safe])
                bundle = self.export()
                payload = json.loads(Path(bundle['bundlePath']).read_text(encoding='utf-8'))
                snapshot = next(item['capture'] for item in payload['captures'] if item['captureId'] == capture_id)
                self.assertEqual(snapshot['control']['locatorCandidates'], [safe])
                small = json.loads((Path(bundle['directory']) / payload['learning']['inputRef']).read_text(encoding='utf-8'))
                lightweight = next(item for item in small['controls'] if item['captureId'] == capture_id)
                self.assertEqual(lightweight['locators'], [safe])

    def test_private_scope_drops_entire_exported_locator_instead_of_only_its_constraint(self):
        for index, scope in enumerate(('[data-token="PRIVATE_SCOPE_SENTINEL"]',
                                       'a[href="file:///C:/Private/PRIVATE_SCOPE_SENTINEL.html"]')):
            with self.subTest(scope=scope):
                capture_id = f'cap-private-scope-{index}'
                self.workspace.save_capture({
                    'captureId': capture_id, 'page': {'url': self.url},
                    'control': {'tagName': 'a', 'selectors': [
                        {'strategy': 'role', 'role': 'link', 'name': '2', 'scope': scope}]},
                    'annotation': {'name': '分页', 'description': '读取已限定区域'}})
                bundle = self.export()
                full_path = Path(bundle['bundlePath'])
                payload = json.loads(full_path.read_text(encoding='utf-8'))
                snapshot = next(item['capture'] for item in payload['captures'] if item['captureId'] == capture_id)
                self.assertEqual(snapshot['control']['selectors'], [])
                small_path = Path(bundle['directory']) / payload['learning']['inputRef']
                small = json.loads(small_path.read_text(encoding='utf-8'))
                lightweight = next(item for item in small['controls'] if item['captureId'] == capture_id)
                self.assertEqual(lightweight['locators'], [])
                for path in (full_path, small_path):
                    self.assertNotIn('PRIVATE_SCOPE_SENTINEL', path.read_text(encoding='utf-8'))

    def test_missing_or_invalid_connection_runtime_or_intent_creates_no_bundle(self):
        invalid = [
            {'connection': None}, {'connection': {}},
            {'connection': {'endpoint': self.connection['endpoint'], 'targetId': ''}},
            {'connection': {'endpoint': 'https://remote.example.test:9222', 'targetId': 'selected'}},
            {'runtime_command': None}, {'runtime_command': []},
            {'runtime_command': ['']}, {'runtime_command': 'Picker.exe --shell'},
            {'intent': 'make-up-a-mode'},
        ]
        for case, changes in enumerate(invalid):
            with self.subTest(case=case):
                with self.assertRaises(WorkspaceError):
                    self.export(**changes)
                self.assertFalse((self.root / 'page-bundles').exists())

    def test_missing_learning_skill_or_page_skill_creates_no_bundle(self):
        self.learning_skill.unlink()
        with self.assertRaisesRegex(WorkspaceError, '学习验证技能'):
            self.export()
        self.assertFalse((self.root / 'page-bundles').exists())
        self.learning_skill.write_text('# Restored fixture\n', encoding='utf-8')
        self.page_skill.unlink()
        with self.assertRaises(WorkspaceError):
            self.export()
        self.assertFalse((self.root / 'page-bundles').exists())

    def test_missing_independent_runtime_skill_creates_no_bundle(self):
        self.runtime_skill.unlink()
        with self.assertRaisesRegex(WorkspaceError, '独立 CDP 操作技能'):
            self.export()
        self.assertFalse((self.root / 'page-bundles').exists())

    def test_legacy_default_and_explicit_receipt_keep_old_format(self):
        for intent in (None, 'context-only'):
            with self.subTest(intent=intent):
                bundle = self.workspace.export_page_bundle(self.url, intent=intent)
                payload = json.loads(Path(bundle['bundlePath']).read_text(encoding='utf-8'))
                for key in ('taskIntent', 'connection', 'runtime', 'learning'):
                    self.assertNotIn(key, payload)
                self.assertFalse(payload['generation']['networkOrBrowserActionsAllowed'])
                self.assertFalse(payload['generation']['businessActionsAllowed'])
                context = Path(bundle['contextPath']).read_text(encoding='utf-8')
                self.assertIn('只接收和理解控件上下文', context)
                self.assertIn('等待用户下一条要求', context)
                self.assertFalse((Path(bundle['directory']) / 'learning').exists())
                self.assertFalse((Path(bundle['directory']) / 'learning-input.json').exists())


if __name__ == '__main__':
    unittest.main()
