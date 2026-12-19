"""Offline behavior checks for the art direction handoff."""
from pathlib import Path
import hashlib
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib


TOOL = Path(__file__).resolve().parents[1] / 'skills/10-dev/03-art-audio/game-art-direction/scripts/review_board.py'


def png(value):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack(">IIBBBBB", 1, 1, 8, 0, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(bytes((0, value)))) + chunk(b'IEND', b''))


class ReviewBoard(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.out = self.root / 'board'
        self.images = [self.root / name for name in ('old.png', 'after.png', 'anchor.png')]
        for index, path in enumerate(self.images):
            path.write_bytes(png(index))

    def run_tool(self, *args, ok=True):
        result = subprocess.run([sys.executable, TOOL, '--task', '选择 <下一步>', '--out', self.out, *args],
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, 0 if ok else 2, result.stderr)
        return result.stdout

    def test_blind_order_and_mapping(self):
        record = self.run_tool('--blind', '--reference', self.images[2], *self.images[:2])
        page = (self.out / 'index.html').read_text()
        self.assertIn('id="view-A" checked', page)
        self.assertIn('选择 &lt;下一步&gt;', page)
        self.assertIn('390px', page)
        self.assertEqual({f.name for f in self.out.iterdir()}, {'A.png','B.png','ref.png','index.html','review.md'})
        for index, path in enumerate(self.images):
            self.assertEqual(path.read_bytes(), png(index))
            self.assertNotIn(path.name, page + (self.out / 'review.md').read_text())
        for row in record.splitlines()[1:]:
            letter, source, digest = row.split('\t')
            self.assertEqual(hashlib.sha256(Path(source).read_bytes()).hexdigest(), digest)
            self.assertEqual((self.out / (letter + '.png')).read_bytes(), Path(source).read_bytes())

    def test_labels_preserve_sequence_and_escape_html(self):
        self.run_tool('--label', '<script>', '--label', '揭示', *self.images[:2])
        page = (self.out / 'index.html').read_text()
        self.assertNotIn('<script>', page)
        self.assertIn('id="together" name="view" checked', page)
        self.assertEqual((self.out / 'A.png').read_bytes(), png(0))
        self.run_tool(*self.images, ok=False)
        self.assertEqual((self.out / 'index.html').read_text(), page)

    def test_invalid_cases_leave_no_partial_board(self):
        a,b,_ = self.images
        for case in [('--blind',a,a), ('--blind',a), ('--blind','--label','A','--label','B',a,b),
                     ('--width','0',a), ('--label','one',a,b), (a,self.root/'missing')]:
            with self.subTest(case=case):
                self.run_tool(*case, ok=False)
                self.assertFalse(self.out.exists())

    def test_repeat_with_original_codes(self):
        self.run_tool('--single', '--width', '360', *self.images)
        self.assertEqual((self.out / 'A.png').read_bytes(), png(0))
        self.assertIn('id="view-A" checked', (self.out / 'index.html').read_text())
