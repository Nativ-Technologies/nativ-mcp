import json
import unittest
from contextlib import contextmanager
from unittest.mock import patch

import httpx

from nativ_mcp.client import NativClient
from nativ_mcp.errors import explain_response, out_of_credits
from nativ_mcp.runtime import HostedRequest, hosted_request

PLANS = "https://dashboard.usenativ.com/credits"
MISSING = "Insufficient credits. Available: 20, Required: 300. Get more: " + PLANS
KEY = HostedRequest(api_key="nativ_x", artifact_store=None)
SIGNED_IN = HostedRequest(api_key="nat_x", artifact_store=None, authentication="oauth")
DIRECTORY = HostedRequest(api_key="nat_x", artifact_store=None, authentication="oauth", in_directory=True)


@contextmanager
def connected(request):
    """The connection a tool call arrives on. None is a server on the person's own computer."""
    token = hosted_request.set(request)
    try:
        yield
    finally:
        hosted_request.reset(token)


def answer(detail, status=402):
    return httpx.Response(status, json={"detail": detail}, request=httpx.Request("POST", "https://api.usenativ.com/x"))


class CreditEntitlementTests(unittest.IsolatedAsyncioTestCase):
    async def message(self, detail, multipart=False):
        client = NativClient("fixture-key")
        http = httpx.AsyncClient(transport=httpx.MockTransport(lambda request: httpx.Response(402, json={"detail": detail})))
        with patch("nativ_mcp.client.httpx.AsyncClient", return_value=http), self.assertRaises(RuntimeError) as caught:
            if multipart:
                await client._request_multipart("/image/localize", files={"image": ("sample.png", b"fixture", "image/png")})
            else:
                await client.translate("Hello", "French", language_code="fr")
        self.assertEqual(caught.exception.code, "insufficient_credits")
        return str(caught.exception)

    async def test_people_learn_how_many_credits_are_missing_and_where_to_get_them(self):
        for connection in (None, KEY, SIGNED_IN):
            for detail in (MISSING, "Insufficient credits. Required: 300, Available: 20"):
                for multipart in (True, False):
                    with self.subTest(connection=connection, detail=detail, multipart=multipart), connected(connection):
                        self.assertEqual(await self.message(detail, multipart),
                                         "Insufficient Nativ credits for this request: it needs 300, and the workspace has 20 left. "
                                         f"The user can get more credits at {PLANS}, then try again.")

    async def test_app_directories_never_see_an_offer(self):
        """OpenAI's rules do not let an app show plans or sell credits. Claude's connection says the same."""
        with connected(DIRECTORY):
            for detail in (MISSING, "Insufficient words. Available: 5, Required: 40", "CSV export comes with Enterprise: https://www.usenativ.com/enterprise/"):
                self.assertEqual(await self.message(detail), "Insufficient Nativ credits for this request.")
            text = str(explain_response(answer("Figma comes with Pro: " + PLANS, 403)))
        self.assertNotIn("usenativ.com", text)

    async def test_other_agreements_and_unusual_answers(self):
        for detail, expected in (
            ("Insufficient words. Available: 5, Required: 40", "Insufficient Nativ words for this request: it needs 40, and the workspace has 5 left. A workspace admin can ask Nativ for more."),
            ("CSV export comes with Enterprise: https://www.usenativ.com/enterprise/", "This workspace's Nativ plan does not cover this request. Nativ said: CSV export comes with Enterprise: https://www.usenativ.com/enterprise/"),
            ("Insufficient credits. Available: -8000, Required: 100", f"Insufficient Nativ credits for this request. The user can get more credits at {PLANS}, then try again."),
            ("Insufficient credits", f"Insufficient Nativ credits for this request. The user can get more credits at {PLANS}, then try again."),
            (None, f"Insufficient Nativ credits for this request. The user can get more credits at {PLANS}, then try again."),
        ):
            with self.subTest(detail=detail):
                self.assertEqual(await self.message(detail), expected)

    async def test_only_links_to_our_own_pages_stay(self):
        kept = str(explain_response(answer("Figma comes with Pro: https://dashboard.usenativ.com/credits.", 403)))
        self.assertIn("Figma comes with Pro: https://dashboard.usenativ.com/credits.", kept)
        for link in ("https://storage.googleapis.com/a/b.png?X-Goog-Signature=1", "https://dashboard.usenativ.com.evil.example/credits", "https://dashboard.usenativ.com/credits?token=abc",
                     "https://dashboard.usenativ.com@evil.example/", "https://api.usenativ.com/files/1", "http://dashboard.usenativ.com/credits"):
            with self.subTest(link=link):
                text = str(explain_response(answer(f"See {link} now", 403)))
                self.assertIn("See [link removed] now", text)

    async def test_a_long_list_says_which_part_could_not_be_paid(self):
        texts = ["Same"] * 1200
        def upstream(paid):
            async def send(client, method, path, *, json_body):
                if not paid:
                    raise out_of_credits(answer(MISSING))
                paid.pop()
                return {"translated_text": json.dumps(["A"] * len(json.loads(json_body["text"])))}
            return send
        for paid, end in (([], " This was part 1 of 3 of a long list."), ([1], " This was part 2 of 3 of a long list. The parts before it were charged.")):
            with self.subTest(paid=len(paid)), patch.object(NativClient, "_request", upstream(list(paid))), self.assertRaises(RuntimeError) as caught:
                await NativClient("nativ_test").translate_batch(texts, "French")
            self.assertTrue(str(caught.exception).endswith("then try again." + end), str(caught.exception))
            self.assertEqual(caught.exception.code, "insufficient_credits")
        with patch.object(NativClient, "_request", upstream([])), self.assertRaises(RuntimeError) as caught:
            await NativClient("nativ_test").translate_batch(texts[:500], "French")
        self.assertTrue(str(caught.exception).endswith("then try again."))


if __name__ == "__main__":
    unittest.main()
