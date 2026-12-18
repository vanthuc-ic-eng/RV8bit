import unittest
import tempfile
from pathlib import Path
from scripts import fe

class TestValidation(unittest.TestCase):
    def setUp(self):
        self.target=fe.load('spec/targets.json')
        self.row=dict.fromkeys(fe.KEYS,0)
        self.row.update(check_warnings=0,structural_errors=0)

    def test_missing_and_corrupt_metrics(self):
        for value in (float('inf'),float('nan'),None,'0',True,1e30):
            with self.assertRaises(ValueError):
                fe.get_number({'ws':value},'ws')
        with self.assertRaises(ValueError):
            fe.get_number({},'ws')

    def test_negative_slack_cannot_pass(self):
        self.assertEqual(fe.evaluate(self.row,self.target),[])
        for k in ('setup_ws_ns','hold_ws_ns','setup_tns_ns','hold_tns_ns'):
            self.assertTrue(fe.evaluate({**self.row,k:-0.00001},self.target))

    def test_electrical_and_counts(self):
        for k in ('setup_vios','hold_vios','slew','cap','fanout','structural_errors','check_warnings'):
            self.assertTrue(fe.evaluate({**self.row,k:1},self.target))

    def test_step_boundary(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            for step in fe.STEPS:
                (p/step).mkdir()
                (p/step/'state_out.json').write_text('{}')
            fe.validate_steps(p)
            (p/'13-openroad-floorplan').mkdir()
            with self.assertRaises(ValueError):
                fe.validate_steps(p)
            (p/'13-openroad-floorplan').rmdir()
            (p/fe.STEPS[7]/'state_out.json').unlink()
            with self.assertRaises(ValueError):
                fe.validate_steps(p)

    def test_relaxed_clock_rejected(self):
        c=fe.load(fe.CONFIG)
        with self.assertRaisesRegex(ValueError,'CLOCK_PERIOD'):
            fe.validate_resolved({**c,'CLOCK_PERIOD':11.5})
