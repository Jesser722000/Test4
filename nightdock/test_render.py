"""Run with python3 -m unittest discover -s nightdock from the project root."""
import runpy
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from PIL import Image
import trimesh


def triangle(size, z):
    return trimesh.Trimesh(
        vertices=[[-size * 0.65, -size, z], [0, size, z], [size * 0.65, -size, z]],
        faces=[[0, 1, 2]], process=False,
    )


def render(*specs):
    # At this angle the world and camera axes coincide. The back triangle
    # extends offscreen and crosses several working strips.
    meshes = {'back': triangle(3, 0.1), 'front': triangle(0.44, -0.1)}
    renderer = Path(__file__).with_name('render.py')
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / 'test.png'
        args = [str(renderer), str(out), '241', '279', '-180', '0', '2', *specs]
        with patch.object(sys, 'argv', args), patch.object(trimesh, 'load', meshes.get):
            runpy.run_path(str(renderer), run_name='__main__')
        with Image.open(out) as image:
            return np.array(image)


class RenderTests(unittest.TestCase):
    def test_large_clipped_face_and_depth_across_strips(self):
        front, back = 'front:ff0000', 'back:0000ff'
        pixels = render(front, back)
        np.testing.assert_array_equal(pixels, render(back, front))
        self.assertEqual(pixels.shape, (279, 241, 3))
        # A solid blue edge and red center straddle multiple strip boundaries.
        self.assertTrue(np.all(pixels[:, 0, 2] > 100))
        self.assertTrue(np.all(pixels[25:-25, 120, 0] > 100))
        self.assertTrue(np.all(pixels[25:-25, 120, 2] == 0))

    def test_background_rounding(self):
        pixels = render('front:ff0000', 'back:0000ff')
        # The background triangle has a single flat shade.
        np.testing.assert_array_equal(pixels[0, 0], pixels[-1, -1])
        np.testing.assert_array_equal(render('front:ff0000')[0, 0], [243, 243, 242])


if __name__ == '__main__':
    unittest.main()
