import unittest

from option_analysis import analyze_option_chain


def make_chain(bullish=True):
    rows = []
    for strike in (22000, 22100, 22200, 22300, 22400, 22500, 22600):
        if bullish:
            ce_oi, pe_oi = (1000, 2200)
            ce_ltp, pe_ltp = (100, 150)
        else:
            ce_oi, pe_oi = (2200, 1000)
            ce_ltp, pe_ltp = (150, 100)
        rows.append({
            "strike": strike,
            "ce": {"oi": ce_oi, "ltp": ce_ltp},
            "pe": {"oi": pe_oi, "ltp": pe_ltp},
        })
    return {"spot": 22300, "chain": rows}


class OptionAnalysisTests(unittest.TestCase):
    def test_bullish_chain_suggests_ce_watch(self):
        result = analyze_option_chain(make_chain(True))
        self.assertEqual(result["suggestion"], "CE WATCH")
        self.assertEqual(result["bias"], "BULLISH_BIAS")
        self.assertGreaterEqual(result["confidence"], 50)

    def test_bearish_chain_suggests_pe_watch(self):
        result = analyze_option_chain(make_chain(False))
        self.assertEqual(result["suggestion"], "PE WATCH")
        self.assertEqual(result["bias"], "BEARISH_BIAS")

    def test_incomplete_chain_waits(self):
        result = analyze_option_chain({"spot": 22300, "chain": []})
        self.assertEqual(result["suggestion"], "WAIT")
        self.assertEqual(result["confidence"], 0)


if __name__ == "__main__":
    unittest.main()
