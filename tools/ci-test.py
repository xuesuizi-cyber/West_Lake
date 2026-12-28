"""Small, offline deployment protocol tests. No network, SSH or real site."""
from contextlib import redirect_stdout
from hashlib import sha256
import importlib.util
from io import BytesIO, StringIO
import json
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'ops'))
import deploy

spec = importlib.util.spec_from_file_location('release', Path(__file__).with_name('ci-release.py'))
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)


def digest(data):
    return sha256(data).hexdigest()


class Deploy(unittest.TestCase):
    def setUp(self):
        scratch = Path('work/ops-test')
        scratch.mkdir(parents=True, exist_ok=True)
        temp = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.current = self.root / 'current'
        self.releases = self.root / 'releases'
        self.releases.mkdir()
        root = patch.object(deploy, 'ROOT', self.root)
        root.start()
        self.addCleanup(root.stop)
        checks = patch.object(deploy, 'check')
        self.check = checks.start()
        self.addCleanup(checks.stop)

    def receive(self, run, commit=True, rollback=False, corrupt=False, attempt=1):
        js = f'assets/index-abcdefg{run}.js'
        site = {'index.html': f'<script type="module" src="/{js}"></script>'.encode(),
                'sw.js': b'worker', js: str(run).encode()}
        files = {name: [len(body), digest(body), ''] for name, body in site.items()}
        request = dict(files=files, packs={}, action='rollback' if rollback else 'deploy', revision='a'*40, run=run, attempt=attempt)
        data = bytearray(json.dumps(request).encode() + b'\n')
        if not rollback:
            for name, body in site.items():
                if not (self.current / name).exists() or (self.current / name).read_bytes() != body:
                    data.extend(body)
        if corrupt:
            data[-1] ^= 1
        with redirect_stdout(StringIO()):
            deploy.receive(BytesIO(data + (b'commit\n' if commit else b'')))

    def test_no_previous_and_failed_first_install(self):
        with self.assertRaisesRegex(ValueError, 'No previous'):
            self.receive(1, rollback=True)
        with self.assertRaisesRegex(ValueError, 'Public checks'):
            self.receive(2, commit=False)
        self.assertFalse(self.current.is_symlink())
        self.assertEqual(list(self.releases.iterdir()), [])

    def test_migration_reuse_fallback_retention_and_rollback(self):
        self.receive(1)
        first = self.current.resolve()
        (self.root / '.history').unlink()
        self.current.unlink()
        self.current.symlink_to(first)
        self.receive(2)
        second = self.current.resolve()
        self.assertTrue((second / 'sw.js').samefile(first / 'sw.js'))
        self.assertTrue((second / 'assets/index-abcdefg1.js').samefile(first / 'assets/index-abcdefg1.js'))
        self.receive(3)
        self.receive(4)
        self.assertFalse(first.exists())
        self.assertFalse(list(self.releases.rglob('index-abcdefg1.js')))
        self.assertTrue((self.current / 'assets/index-abcdefg2.js').exists())
        self.receive(5, rollback=True)
        self.assertIn('abcdefg3', (self.current / 'index.html').read_text())
        self.assertTrue((self.current / 'assets/index-abcdefg4.js').exists())
        with self.assertRaisesRegex(ValueError, 'Stale'):
            self.receive(4)

    def test_recover_interrupted_first_install_and_subsequent_switch(self):
        # Simulate an uncatchable process exit by skipping the finally cleanup.
        with patch.object(deploy, 'recover'), self.assertRaisesRegex(ValueError, 'Public checks'):
            self.receive(1, commit=False)
        self.assertTrue(self.current.is_symlink())
        deploy.recover()
        self.assertFalse(self.current.is_symlink())
        self.assertFalse(list(self.releases.iterdir()))
        self.receive(2)
        old = self.current.resolve()
        with patch.object(deploy, 'recover'), self.assertRaisesRegex(ValueError, 'Public checks'):
            self.receive(3, commit=False)
        self.assertNotEqual(self.current.resolve(), old)
        # Even a stale invocation repairs the site before processing the request.
        with self.assertRaisesRegex(ValueError, 'Stale'):
            self.receive(3)
        self.assertEqual(self.current.resolve(), old)
        self.assertFalse((self.root / '.pending').exists())

    def test_recover_after_commit_before_cleanup(self):
        for run in (1, 2, 3):
            self.receive(run)
        with patch.object(deploy, 'recover'):
            self.receive(4)
        self.assertEqual(len(list(self.releases.iterdir())), 4)
        active = self.current.resolve()
        deploy.recover()
        deploy.recover()
        self.assertEqual(self.current.resolve(), active)
        self.assertEqual(len(list(self.releases.iterdir())), 3)
        self.assertFalse((self.root / '.pending').exists())

    def test_rollback_lost_acknowledgement_is_idempotent(self):
        self.receive(1)
        first = self.current.resolve()
        self.receive(2)
        second = self.current.resolve()
        with patch.object(deploy, 'send', side_effect=[None, BrokenPipeError()]), self.assertRaises(BrokenPipeError):
            self.receive(3, rollback=True)
        self.assertEqual(self.current.resolve(), first)
        self.receive(3, rollback=True, attempt=2)
        self.assertEqual(self.current.resolve(), first)
        self.receive(4, rollback=True)
        self.assertEqual(self.current.resolve(), second)
        with self.assertRaisesRegex(ValueError, 'Stale'):
            self.receive(3, rollback=True, attempt=3)

    def test_uncommitted_rollback_recovery_does_not_count_as_success(self):
        self.receive(1)
        first = self.current.resolve()
        self.receive(2)
        second = self.current.resolve()
        with patch.object(deploy, 'recover'), self.assertRaisesRegex(ValueError, 'Public checks'):
            self.receive(3, rollback=True, commit=False)
        deploy.recover()
        self.assertEqual(self.current.resolve(), second)
        self.receive(3, rollback=True, attempt=2)
        self.assertEqual(self.current.resolve(), first)

    def test_rollback_rejects_tampered_release(self):
        self.receive(1)
        first = self.current.resolve()
        self.receive(2)
        (first / 'index.html').write_text('bad site')
        with self.assertRaisesRegex(ValueError, 'Corrupt rollback target'):
            self.receive(3, rollback=True)
        self.assertIn('abcdefg2', (self.current / 'index.html').read_text())

    def test_broken_upload_probes_and_disconnect_keep_old_site(self):
        self.receive(1)
        old = self.current.resolve()
        with self.assertRaisesRegex(ValueError, 'SHA-256'):
            self.receive(2, corrupt=True)
        with self.assertRaisesRegex(ValueError, 'Public checks'):
            self.receive(3, commit=False)
        self.check.side_effect = OSError('local probe failed')
        with self.assertRaises(OSError):
            self.receive(4)
        self.assertEqual(self.current.resolve(), old)
        self.assertEqual(list(self.releases.iterdir()), [old])

    def test_unsafe_paths_and_archive_types(self):
        for name in ('/tmp/a', '../other', 'x/../../a', 'a/./b', 'a//b', '.ssh/authorized_keys', 'x\n'):
            self.assertFalse(deploy.valid_path(name))
        data = b'example'
        archive = BytesIO()
        with tarfile.open(fileobj=archive, mode='w', format=tarfile.USTAR_FORMAT) as tar:
            for name in ('public/a', 'public/b'):
                info = tarfile.TarInfo(name)
                info.size = len(data)
                tar.addfile(info, BytesIO(data))
            link = tarfile.TarInfo('public/c')
            link.type = tarfile.SYMTYPE
            link.linkname = '/etc/passwd'
            tar.addfile(link)
        archive.seek(0)
        info = [len(data), digest(data), 'web']
        deploy.restore(archive, {'b': info}, self.root)
        self.assertFalse((self.root / 'a').exists())
        self.assertEqual((self.root / 'b').read_bytes(), data)
        with self.assertRaisesRegex(ValueError, 'regular'):
            deploy.restore(archive, {'c': info}, self.root)
        self.assertFalse((self.root / 'c').is_symlink())

    def test_reject_partial_or_modified_asset_uploads(self):
        pack = dict(file='pack.tar', tag='v2.0.0', bytes=42, sha256='a'*64)
        asset = dict(name=pack['file'], size=42, state='uploaded', digest='sha256:' + pack['sha256'])
        for changes in (dict(size=41), dict(state='starter'), dict(digest='sha256:' + 'b'*64)):
            with self.assertRaises(ValueError):
                release.verify([pack], pack['tag'], [asset | changes], exact=True)
        with self.assertRaises(ValueError):
            release.verify([pack], pack['tag'], [], exact=True)


if __name__ == '__main__':
    unittest.main()
