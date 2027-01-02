"""Exercise the release check on a disposable menu, never the working pack."""
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
from pathlib import Path
import runpy
import shutil
from tempfile import TemporaryDirectory
import unittest


class OfflineMenuTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        script = runpy.run_path(str(Path(__file__).with_name('build-game-menu.py')))
        self.check = script['check']
        for key in ('base.html', 'host.js', 'assets/bg-loading.gif',
                    'assets/feedback-button-c3-884.png', 'assets/press-anywhere-label.png'):
            (self.root / key).parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(script['offline'] / key, self.root / key)
        script['freeze'](self.root)

    def snapshot(self):
        return {file: sha256(file.read_bytes()).digest() for file in self.root.rglob('*') if file.is_file()}

    def test_normalize_only_text_line_endings(self):
        page = self.root / 'local.html'
        page.write_bytes(page.read_bytes().replace(b'\r\n', b'\n').replace(b'\n', b'\r\n'))
        self.assertEqual(0, self.check(self.root))

    def test_read_only_difference_report(self):
        (self.root / 'assets/home.js').unlink()
        (self.root / 'assets/game-entry-map.jpg').write_bytes(b'\x00\r\n')
        (self.root / 'assets/old.js').write_text('legacy')
        before = self.snapshot()
        output = StringIO()
        with redirect_stdout(output):
            self.assertEqual(3, self.check(self.root))
        for line in ('add: assets/home.js', 'update: assets/game-entry-map.jpg', 'review extra: assets/old.js'):
            self.assertIn(line, output.getvalue())
        self.assertEqual(before, self.snapshot())

    def test_missing_frame_is_not_a_clean_host(self):
        (self.root / 'base.html').write_text('<html></html>')
        output = StringIO()
        with redirect_stdout(output):
            self.assertEqual(3, self.check(self.root))
        self.assertIn('review host references: base.html', output.getvalue())


if __name__ == '__main__':
    unittest.main()
