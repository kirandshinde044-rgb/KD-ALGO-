import json
import unittest
from unittest.mock import patch

from dhan_provider import DhanAPIError, DhanProvider


class FakeResponse:
    def __init__(self, payload):
        self.payload = json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self.payload


class DhanProviderTests(unittest.TestCase):
    def setUp(self):
        self.client = DhanProvider("client-id", "test-token")

    @patch("dhan_provider.urlopen")
    def test_ltp_sends_grouped_ids_and_parses_all_indices(self, mocked):
        mocked.return_value = FakeResponse({
            "status": "success",
            "data": {"IDX_I": {
                "13": {"last_price": 24500.5},
                "25": {"last_price": 52000.0},
                "51": {"last_price": 81000.25},
            }},
        })
        instruments = {
            "NIFTY 50": ("IDX_I", "13"),
            "BANK NIFTY": ("IDX_I", "25"),
            "SENSEX": ("IDX_I", "51"),
        }
        rows = self.client.index_ltp(instruments)
        self.assertEqual([r["last_price"] for r in rows], [24500.5, 52000.0, 81000.25])
        request = mocked.call_args.args[0]
        self.assertEqual(request.full_url, "https://api.dhan.co/v2/marketfeed/ltp")
        self.assertEqual(json.loads(request.data), {"IDX_I": [13, 25, 51]})
        self.assertEqual(request.get_header("Access-token"), "test-token")

    @patch("dhan_provider.urlopen")
    def test_ltp_fails_closed_when_quote_is_missing(self, mocked):
        mocked.return_value = FakeResponse({
            "status": "success",
            "data": {"IDX_I": {"13": {"last_price": 24500.5}}},
        })
        with self.assertRaisesRegex(DhanAPIError, "missing one or more"):
            self.client.index_ltp({
                "NIFTY 50": ("IDX_I", "13"),
                "BANK NIFTY": ("IDX_I", "25"),
            })

    @patch("dhan_provider.urlopen")
    def test_option_chain_payload_and_atm_premium(self, mocked):
        mocked.return_value = FakeResponse({
            "status": "success",
            "data": {
                "last_price": 22510.0,
                "oc": {
                    "22400": {"ce": {"last_price": 150, "oi": 1000}, "pe": {"last_price": 40, "oi": 2000}},
                    "22500": {"ce": {"last_price": 100, "oi": 3000}, "pe": {"last_price": 90, "oi": 4000}},
                    "22600": {"ce": {"last_price": 60, "oi": 5000}, "pe": {"last_price": 160, "oi": 6000}},
                },
            },
        })
        result = self.client.option_chain("13", "IDX_I", "2027-01-07")
        self.assertEqual(result["atm_strike"], 22500.0)
        self.assertEqual(result["combined_atm_premium"], 190.0)
        request = mocked.call_args.args[0]
        self.assertEqual(request.full_url, "https://api.dhan.co/v2/optionchain")
        self.assertEqual(json.loads(request.data), {
            "UnderlyingScrip": 13,
            "UnderlyingSeg": "IDX_I",
            "Expiry": "2027-01-07",
        })

    @patch("dhan_provider.urlopen")
    def test_non_success_response_is_rejected(self, mocked):
        mocked.return_value = FakeResponse({"status": "failure", "remarks": "invalid token"})
        with self.assertRaisesRegex(DhanAPIError, "invalid token"):
            self.client.post("/marketfeed/ltp", {"IDX_I": [13]})

    @patch("dhan_provider.urlopen")
    def test_http_error_body_is_not_exposed(self, mocked):
        from io import BytesIO
        from urllib.error import HTTPError

        mocked.side_effect = HTTPError(
            "https://api.dhan.co/v2/marketfeed/ltp",
            401,
            "Unauthorized",
            {},
            BytesIO(b"upstream echoed sensitive-request-data"),
        )
        with self.assertRaises(DhanAPIError) as caught:
            self.client.post("/marketfeed/ltp", {"IDX_I": [13]})
        self.assertEqual(str(caught.exception), "Dhan API returned HTTP 401.")
        self.assertNotIn("sensitive-request-data", str(caught.exception))

    def test_credentials_required(self):
        with self.assertRaisesRegex(DhanAPIError, "credentials"):
            DhanProvider("", "")


if __name__ == "__main__":
    unittest.main()
