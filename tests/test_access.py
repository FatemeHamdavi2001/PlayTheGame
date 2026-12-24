"""Integration checks against a disposable instance, never the live database."""
import json
import os
from pathlib import Path
import secrets
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen


class AccessTest(unittest.TestCase):
    def setUp(self):
        data = tempfile.TemporaryDirectory()
        self.data = data
        self.addCleanup(data.cleanup)
        self.password = secrets.token_urlsafe(24)
        app = subprocess.Popen(
            [sys.executable, '-u', '-c', '''
from src.server import ThreadingHTTPServer, H
srv = ThreadingHTTPServer(('127.0.0.1', 0), H)
print('listen:', srv.server_port)
srv.serve_forever()
'''], cwd=Path(__file__).resolve().parents[1], stdout=subprocess.PIPE, text=True,
            env=dict(os.environ, DATA_DIR=data.name, ADMIN_PASSWORD=self.password,
                     SECRET_KEY=secrets.token_hex(32)),
        )
        self.addCleanup(app.stdout.close)
        self.addCleanup(app.wait, 5)
        self.addCleanup(app.terminate)
        for line in app.stdout:
            if line.startswith('listen:'):
                self.base = 'http://127.0.0.1:' + line.split()[1] + '/api/'
                break
        else:
            self.fail('server failed to start')

    def request(self, path, body=None, token=None, status=200):
        headers = {'Content-Type': 'application/json'}
        if token:
            headers['Authorization'] = 'Bearer ' + token
        data = None if body is None else json.dumps(body).encode()
        try:
            response = urlopen(Request(self.base + path, data, headers), timeout=5)
        except HTTPError as err:
            response = err
        with response:
            self.assertEqual(response.status, status, path)
            return response.read(), response.headers.get('Content-Type', '')

    def api(self, path, body=None, token=None, status=200):
        raw, _ = self.request(path, body, token, status)
        return json.loads(raw)

    def private_for(self, round_id):
        with sqlite3.connect(Path(self.data.name) / 'ptg.sqlite3') as con:
            raw = con.execute('SELECT game_data FROM rounds WHERE id=?', (round_id,)).fetchone()[0]
        return json.loads(raw)['private']

    def test_shared_login_and_stage(self):
        for route in ('active', 'scores', 'profile', 'my-stage', 'topics', 'me', 'round-result?round_id=1'):
            self.api(route, status=401)
        self.api('begin-round', {}, status=401)
        app_url = self.base.rsplit('api/', 1)[0]
        with urlopen(app_url + 'admin', timeout=5) as page:
            self.assertEqual(page.status, 200)
            page_html = page.read()
            self.assertIn(b'id="scr-setup"', page_html)
            self.assertIn(b'calendar: "persian"', page_html)
            self.assertIn(b'timeZone: "Asia/Tehran"', page_html)
        with urlopen(app_url + 'organizer', timeout=5) as page:
            self.assertEqual(page.status, 200)
            organizer_html = page.read()
            self.assertIn(b'id="admin-login"', organizer_html)
            self.assertIn(b'id="panel"', organizer_html)
            self.assertNotIn(b'id="scr-setup"', organizer_html)
        account = dict(username='Admin', first_name='سارا', last_name='آزمایشی',
                       student_id='40111111', phone='09120000000', major='علوم کامپیوتر',
                       education_level='کارشناسی', password=secrets.token_hex(12) + 'aA1')
        self.api('register', account, status=409)
        self.api('login', account, status=401)
        admin = self.api('login', dict(username='admin', password=self.password))
        self.assertEqual(admin['role'], 'admin')
        panel, panel_type = self.request('admin/panel', token=admin['token'])
        self.assertIn('text/html', panel_type)
        self.assertIn(b'id="panel"', panel)
        self.assertNotIn(b'<!DOCTYPE HTML>', panel.upper())
        panel_html = panel.decode('utf-8')
        main_end = panel_html.index('</main>')
        for dialog_id in ('result-editor', 'player-rewards-editor', 'player-password-editor', 'player-purge-dialog'):
            self.assertGreater(panel_html.index(f'id="{dialog_id}"'), main_end,
                               f'{dialog_id} must not live inside a tab hidden with display:none')
        self.request('admin/panel', status=403)
        account['username'] = 'student'
        player = self.api('register', account)['player_token']
        self.api('admin/active', {}, player, 403)
        self.api('admin/active', dict(games=['predict', 'sort'], mode='sort', stage=3, lang='py', open=1), admin['token'], 400)
        self.api('admin/active', dict(games=['sort', 'predict', 'graph', 'flash', 'sort'], stage=3), admin['token'], 400)
        self.api('admin/active', dict(games=['unknown'], stage=3), admin['token'], 400)
        alternate = self.api('admin/active', dict(games=['predict', 'sort'], mode='predict', stage=2, lang='py'), admin['token'])
        self.assertEqual((alternate['stage']['games'], alternate['stage']['mode']), (['predict', 'sort'], 'predict'))
        games = ['sort', 'predict', 'flash', 'graph']
        self.api('admin/active', dict(games=games, mode='sort', stage=3, lang='py', open=1), admin['token'])
        active = self.api('active', token=player)
        self.assertEqual(active['games'], games)
        game = self.api('begin-round', {}, player)
        self.assertEqual((game['mode'], game['game_index'], game['games_total']), ('sort', 1, 4))
        self.assertNotIn('data', game['game'], 'question data must stay hidden until the server starts the round')
        self.api('round-start', {'round_token': game['round_token']}, player)
        private = self.private_for(game['round_id'])
        answer = dict(round_token=game['round_token'], response={'order': private['order']})
        self.api('finish-round', answer, status=401)
        saved = self.api('finish-round', answer, player)
        self.assertTrue(saved['win'])
        self.assertEqual(self.api('finish-round', answer, player), saved)
        self.assertEqual(self.api(f'round-result?round_id={game["round_id"]}', token=player),
                         {'ok': True, 'finished': True, 'result': saved})
        progress = self.api('my-stage', token=player)
        self.assertFalse(progress['played'])
        self.assertEqual((progress['games_played'], progress['next_mode']), (1, 'predict'))
        board = self.api('scores', token=player)
        self.assertEqual((board[0]['games_played'], board[0]['games_total']), (1, 4))

        # Quitting the second game records its partial score but preserves game one.
        second = self.api('begin-round', {}, player)
        self.assertEqual((second['mode'], second['game_index']), ('predict', 2))
        partial = self.api('finish-round', dict(round_token=second['round_token'], forfeit=True), player)
        self.assertTrue(partial['ok'])
        progress = self.api('my-stage', token=player)
        self.assertFalse(progress['played'])
        self.assertEqual((progress['games_played'], progress['games_total']), (2, 4))
        third = self.api('begin-round', {}, player)
        self.assertEqual((third['mode'], third['game_index']), ('flash', 3))
        board = self.api('scores', token=player)
        self.assertEqual((len(board), board[0]['games_played'], board[0]['games_total']), (1, 2, 4))
        results = self.api('admin/results', token=admin['token'])
        self.assertEqual(len(results['rows']), 2)
        self.assertEqual([row['win'] for row in results['rows']], [1, 0])
        result_id = results['rows'][0]['id']
        self.api('admin/result', dict(action='update', score_id=result_id, score=4321, win=1), player, 403)
        self.api('admin/result', dict(action='update', score_id=result_id, score=1_000_001, win=1), admin['token'], 400)
        self.api('admin/result', dict(action='update', score_id=result_id, score=4321, win=1), admin['token'])
        results = self.api('admin/results', token=admin['token'])
        self.assertEqual(results['rows'][0]['score'], 4321)
        self.api('admin/result', dict(action='delete', score_id=result_id), admin['token'])
        results = self.api('admin/results', token=admin['token'])
        self.assertEqual(len(results['rows']), 1)
        self.assertEqual(self.api('scores', token=player)[0]['games_played'], 1)
        self.api('admin/results/reset', {}, admin['token'], 400)
        reset = self.api('admin/results/reset', {'confirmation': 'حذف نتایج'}, admin['token'])
        self.assertEqual(reset['deleted'], 1)
        self.assertEqual(self.api('admin/results', token=admin['token'])['total'], 0)
        self.assertEqual(self.api('admin/players', token=admin['token'])['total'], 1)

        retained = self.api('current-round', token=player)
        self.assertTrue(retained['active'])
        self.assertEqual(retained['mode'], 'flash')
        self.api('finish-round', {
            'round_token': retained['round_token'], 'forfeit': True, 'reason': 'quit',
        }, player)
        self.api('admin/active', dict(mode='sort', stage=4, open=1), admin['token'])
        self.assertEqual(self.api('scores', token=player), [])
        self.assertEqual(self.api('begin-round', {}, player)['mode'], 'sort')
        player_id = self.api('admin/players', token=admin['token'])['players'][0]['id']
        self.api('admin/player', dict(action='delete', player_id=player_id), admin['token'])
        self.assertEqual(self.api('admin/players', token=admin['token'])['total'], 0)
        self.assertEqual(self.api('admin/results', token=admin['token'])['total'], 0)
