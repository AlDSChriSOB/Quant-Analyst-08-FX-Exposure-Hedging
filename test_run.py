import unittest
from run import after_shock,analyse,HERE,rows
class FxTest(unittest.TestCase):
    def test_quote_direction(self):
        n={('USD','near'):[120.,0.]}; a={('USD','near'):1.2}; s={('USD','near'):1.5}
        self.assertAlmostEqual(after_shock(n,a,s,0),-20)
        self.assertEqual(after_shock(n,a,s,1),0)
    def test_natural_offset(self):
        n={('GBP','near'):[40.,-40.]}; a={('GBP','near'):.85}; s={('GBP','near'):.75}
        self.assertEqual(after_shock(n,a,s,0),0)
    def test_invalid_quote(self):
        n={('USD','near'):[120.,0.]}; a={('USD','near'):1.2}; s={('USD','near'):0.}
        with self.assertRaises(ValueError):after_shock(n,a,s,.5)
    def test_release(self):
        f,x,s,r=analyse(list(rows((HERE/'source.csv').read_bytes())),list(rows((HERE/'demo_positions.csv').read_bytes())))
        self.assertEqual((len(f),len(s),r['historical_overlapping_joint_windows']),(511,4,451))
        self.assertFalse(r['forward_quotes_used']);self.assertEqual(s[-1]['historical_worst_loss_eur'],0)
        self.assertGreater(s[0]['historical_p95_loss_eur'],s[1]['historical_p95_loss_eur'])
