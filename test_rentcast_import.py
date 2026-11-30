import io
import json
import unittest
import urllib.error
from unittest.mock import patch

import rentcast_import as importer


class Response:
    def __init__(self, value):
        self.value = value

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, size):
        return self.value[:size]


class ImportTests(unittest.TestCase):
    def test_bad_arguments_are_rejected(self):
        for args in ([], ["--zip", "1234"], ["--zip", "30303", "--limit", "101"]):
            with self.subTest(args=args), self.assertRaises(SystemExit), patch("sys.stderr", io.StringIO()):
                importer.parse_args(args)

    def test_fetch_sends_one_request_with_bounded_parameters(self):
        with patch.object(importer.urllib.request, "build_opener") as build:
            build.return_value.open.return_value = Response(json.dumps([{"id": "p1"}]).encode())
            result = importer.fetch_listings("secret", "30303", 50)
        self.assertEqual(result, [{"id": "p1"}])
        build.return_value.open.assert_called_once()
        request = build.return_value.open.call_args.args[0]
        self.assertEqual(request.get_header("X-api-key"), "secret")
        self.assertEqual(request.full_url, importer.ENDPOINT + "?zipCode=30303&limit=50&status=Active")

    def test_unexpected_and_oversized_results_fail(self):
        for body in (b"{}", b'[{"id":""}]', b"x" * (importer.MAX_RESPONSE_BYTES + 1)):
            with self.subTest(length=len(body)), patch.object(importer.urllib.request, "build_opener") as build:
                build.return_value.open.return_value = Response(body)
                with self.assertRaises(ValueError):
                    importer.fetch_listings("secret", "30303", 50)

    def test_redirect_is_refused(self):
        with self.assertRaises(urllib.error.HTTPError):
            request = importer.urllib.request.Request(importer.ENDPOINT)
            importer.NoRedirect().redirect_request(request, None, 302, "", {}, "https://example.com")

    def test_cancellation_never_connects(self):
        with patch.dict("os.environ", {"DATABASE_URL": "unused", "RENTCAST_API_KEY": "unused"}):
            with patch("builtins.input", return_value="no"), patch.object(importer.psycopg, "connect") as connect:
                importer.main(["--zip", "30303"])
                connect.assert_not_called()

    def test_insecure_connection_does_not_send_request(self):
        with patch.dict("os.environ", {"DATABASE_URL": "unused", "RENTCAST_API_KEY": "unused"}):
            with patch("builtins.input", return_value="FETCH"), patch.object(importer.psycopg, "connect") as connect:
                conn = connect.return_value.__enter__.return_value
                conn.pgconn.ssl_in_use = False
                with patch.object(importer, "fetch_listings") as fetch:
                    with self.assertRaisesRegex(RuntimeError, "must use SSL"):
                        importer.main(["--zip", "30303"])
                    fetch.assert_not_called()

    def test_status_uses_ssl_connection(self):
        with patch.dict("os.environ", {"DATABASE_URL": "unused"}):
            with patch.object(importer.psycopg, "connect") as connect, patch("sys.stdout", new_callable=io.StringIO) as output:
                conn = connect.return_value.__enter__.return_value
                conn.pgconn.ssl_in_use = True
                conn.execute.return_value.fetchone.return_value = (0,)
                importer.main(["--status"])
                self.assertIn("0/10", output.getvalue())


if __name__ == "__main__":
    unittest.main()
