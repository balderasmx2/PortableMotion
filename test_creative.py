import unittest
import numpy as np
from camera import camera_path
from engine import similarity_metrics
from sync import align

class Creative(unittest.TestCase):
    def path(self,seed,strength=100):
        rows=[{} for _ in range(72)]
        camera_path(rows,{'width':768,'height':432},24,'documentary',strength,seed,1,.4)
        return rows
    def test_reproduce(self):
        self.assertEqual(self.path(30),self.path(30))
        self.assertNotEqual(self.path(1),self.path(2))
    def test_bounds(self):
        self.assertTrue(all(r['zoom']==1 for r in self.path(2,0)))
        with self.assertRaises(ValueError):self.path(1,201)
        self.assertTrue(all(1<r['zoom']<=1.14 for r in self.path(22)))
    def test_alignment(self):
        expected=[0,1,2,2,3,5,6,7,8,9]
        self.assertEqual(align(np.eye(10,dtype=np.float32)[expected]),expected)
    def test_similarity(self):
        a=np.arange(90*160,dtype=np.uint8).reshape(90,160)
        self.assertEqual(similarity_metrics(a,a),dict(phash_distance=0,ssim=1))
        self.assertLess(similarity_metrics(a,255-a)['ssim'],.3)
