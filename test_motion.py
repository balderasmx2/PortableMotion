import unittest,tempfile
import motion as pm
from engine import plan
from pathlib import Path
class MotionTests(unittest.TestCase):
    def pattern(self):
        return [[0 if i==0 or i%4==1 else 6,4,0,1,4,False] for i in range(25)]
    def test_periodic(self):
        r=plan(self.pattern(),768,432)
        self.assertEqual([x['frame'] for x in r if x['repair']],[5,9,13,17,21])
    def test_cut(self):
        a=self.pattern();a[14][-1]=True
        r=plan(a,768,432)
        self.assertFalse(r[13]['repair'])
        self.assertFalse(r[14]['repair'])
    def test_fast(self):
        a=self.pattern();a[10][4]=120
        self.assertFalse(plan(a,768,432)[9]['repair'])
    def test_static(self):
        self.assertTrue(all(not r['repair'] and r['zoom']==1 for r in plan([[0,0,0,1,0,False]]*40,768,432)))
    def test_pan(self):
        self.assertTrue(all(r['zoom']==1 for r in plan([[6,4,1,1,4,False]]*40,768,432)))
    def test_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            c=Path(tmp)
            (c/'data.json').write_text('{"meta":{"fps":"24/1"},"rows":[{"frame":0}],"source_id":"T"}')
            pm.log(c,'scan',{})
            with self.assertRaises(ValueError):pm.dispatch(c,['review','hold','x'])
            pm.dispatch(c,['inspect','0','0'])
            with self.assertRaises(ValueError):pm.dispatch(c,['review','clear','x'])
            self.assertFalse(pm.dispatch(c,['review','needs_review','x'])['clearance'])
            with self.assertRaises(ValueError):pm.dispatch(c,['brief'])

class Evidence(unittest.TestCase):
    def test_changed_pixels(self):
        import numpy as np
        import cv2
        from engine import flag_sheet
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'flag-1.jpg'
            a=np.zeros((10,20,3),np.uint8)
            self.assertTrue(flag_sheet(a,a,a,path)['identical'])
            b=a.copy();b[1:3]=33;b[3:5]=32
            result=flag_sheet(a,b,a,path)
            self.assertFalse(result['identical'])
            self.assertEqual(result['changed_pct'],20)
            self.assertEqual(cv2.imread(str(path)).shape[:2],(160,1280))

class Extended(unittest.TestCase):
    def test_extended(self):
        rows=[dict(frame=i,cut=False,fast=False,dip=i%6==0,repair=i%6==0 and 0<i<60 and i!=18,ssim=.999,changed_pct=.01,phash_distance=1) for i in range(61)]
        self.assertEqual(pm.extend_cadence(rows),[18])
        rows[18].update(repair=False,ssim=.92)
        self.assertEqual(pm.extend_cadence(rows),[])
        rows[18].update(ssim=.999)
        rows[19]['fast']=True
        self.assertEqual(pm.extend_cadence(rows),[])
    def test_tiles(self):
        from engine import tiled_mid
        import numpy as np
        a=np.random.default_rng(22).integers(0,256,(701,1081,3),dtype=np.uint8)
        self.assertTrue(np.array_equal(tiled_mid(a,a,lambda x,y:x),a))

class CompareTests(unittest.TestCase):
    def test_candidates_require_residual_and_leave_source_untouched(self):
        rows=[dict(frame=i,cut=False,fast=False,dip=i%6==0,repair=i%6==0 and 0<i<60 and i!=18,ssim=.999,changed_pct=.01,phash_distance=1) for i in range(61)]
        self.assertEqual(pm.candidate_followup(rows,[18,19]),[18])
        self.assertEqual(pm.candidate_followup(rows,[19]),[])
        self.assertFalse(rows[18]['repair'])

    def test_packet_guards(self):
        from unittest.mock import patch
        signature=([(0,1)], [[(0,1,'aac')]])
        for other in [([(1,1)],signature[1]),(signature[0],[[(0,1,'changed')]])]:
            with patch.object(pm,'packet_signature',side_effect=[signature,other]):
                self.assertFalse(pm.verify_packets('src','dst')['verified'])
        with patch.object(pm,'packet_signature',return_value=(signature[0],[])):
            result=pm.verify_packets('src','dst')
            self.assertTrue(result['verified'])
            self.assertIsNone(result['audio_match'])

    def test_compare_policy(self):
        from unittest.mock import patch
        import json
        dispatch=pm.dispatch
        with tempfile.TemporaryDirectory() as tmp:
            case=Path(tmp)
            (case/'data.json').write_text(json.dumps(dict(rows=[],source_id='fixture',meta=dict(fps='24/1'))))
            (case/'events.jsonl').touch()
            for verified,eligible,count in [(False,[18],1),(True,[],1),(True,[18],2)]:
                first=dict(remaining=[18],followup_frames=eligible,packets=dict(verified=verified))
                second=dict(remaining=[32],extra_frames=[18],packets=dict(verified=True))
                with patch.object(pm,'dispatch',side_effect=[first,second]) as run:
                    result=dispatch(case,['render','smooth','flow','compare'])
                    self.assertEqual(run.call_count,count)
                    self.assertFalse(result['clearance'])
                    if count==2:
                        self.assertEqual(result['introduced'],[32])
                        self.assertEqual(result['resolved'],[18])
