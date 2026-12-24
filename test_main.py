import os
import struct
import subprocess
import sys
import tempfile
import unittest

import main


class TestEntry(unittest.TestCase):
    def test_png_signature_dims_and_size(self):
        data = main.encode_png(main.render())
        self.assertTrue(data.startswith(b"\x89PNG\r\n\x1a\n"))
        w, h = struct.unpack(">II", data[16:24])
        self.assertEqual((w, h), (1024, 1024))
        self.assertLessEqual(len(data), 1024 * 1024)

    def test_render_is_deterministic_and_colorful(self):
        a, b = main.render(), main.render()
        self.assertEqual(a, b)
        self.assertEqual(len(a), 1024 * 1024 * 3)
        colors = {a[i:i + 3] for i in range(0, len(a), 997 * 3)}
        self.assertGreater(len(colors), 30)

    def test_main_writes_entry_png(self):
        with tempfile.TemporaryDirectory() as d:
            env = dict(os.environ, OUTPUT_DIR=d)
            subprocess.run([sys.executable, "main.py"], check=True, env=env,
                           cwd=os.path.dirname(os.path.abspath(__file__)))
            path = os.path.join(d, "entry.png")
            self.assertTrue(os.path.exists(path))
            self.assertLessEqual(os.path.getsize(path), 1024 * 1024)


if __name__ == "__main__":
    unittest.main()
