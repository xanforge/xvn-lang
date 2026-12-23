"""150+ module standard library: catalogue, import-all, smoke-call every
new module, sandbox policy, and spot-checked correctness."""
import os
import unittest

from xvn_lang.interpreter import Interpreter
from xvn_lang.stdlib_lib import REGISTRY, catalogue, SANDBOX_SAFE


def load(name, sandbox=False):
    interp = Interpreter(sandbox=sandbox)
    return interp.load_module(name, name).values


# One real call per new module: name -> (function, args)
SMOKE = {
    "algebra": ("quadratic", (1, -5, 6)), "geometry": ("circle_area", (1,)),
    "trigonometry": ("sin_deg", (90,)), "vectors": ("dot", ([1, 2], [3, 4])),
    "matrix": ("transpose", ([[1, 2], [3, 4]],)), "statistics": ("mean", ([1, 2, 3],)),
    "probability": ("combinations", (5, 2)), "number_theory": ("is_prime", (7,)),
    "fractions": ("add", ([1, 2], [1, 3])), "percentages": ("of", (20, 500)),
    "sequences": ("arithmetic", (2, 3, 4)), "calculus": ("integral", (lambda x: x, 0, 1)),
    "units": ("celsius_to_fahrenheit", (100,)), "angles": ("compass", (45,)),
    "coordinates": ("haversine_km", ([6.5, 3.4], [9.1, 7.5])),
    "interpolation": ("linear", (0, 10, 0.5)),
    "text": ("reverse", ("abc",)), "slug": ("make", ("Hello Warri!",)),
    "case": ("snake", ("helloWorld now",)), "words": ("count_words", ("a b c",)) if False else ("longest", ("a bb ccc",)),
    "sentences": ("count", ("One. Two!",)), "edit_distance": ("levenshtein", ("kitten", "sitting")),
    "readability": ("syllables", ("hello",)), "wrap": ("truncate", ("hello world", 8)),
    "pluralize": ("plural", ("city",)), "morse": ("encode", ("SOS",)),
    "nato": ("word_for", ("B",)), "roman": ("to_roman", (2026,)),
    "number_words": ("to_words", (42,)), "caesar": ("rot13", ("hello",)),
    "soundex": ("code", ("Robert",)),
    "lists": ("chunk", ([1, 2, 3, 4], 2)), "dicts": ("pick", ({"a": 1, "b": 2}, ["a"])),
    "sets": ("union", ([1, 2], [2, 3])), "stack": ("push", ([], 1)),
    "queue": ("enqueue", ([], 1)), "heap": ("smallest", ([3, 1, 2], 2)),
    "counter": ("most_common", (["a", "b", "a"], 1)), "table": ("column", ([{"x": 1}, {"x": 2}], "x")),
    "graph": ("bfs", ({"a": ["b"], "b": []}, "a")), "tree": ("count", ({"value": 1, "children": [{"value": 2, "children": []}]},)),
    "cache": ("put", ({"capacity": 2, "data": {}, "order": []}, "k", 1)),
    "trie": ("insert", ({}, "warri")), "sorting": ("quick", ([3, 1, 2],)),
    "searching": ("binary", ([1, 2, 3], 2)),
    "encoding": ("base64_encode", ("xvn",)), "bits": ("to_binary", (5,)),
    "checksum": ("luhn_valid", ("4242424242424242",)), "uuids": ("is_valid", ("123e4567-e89b-12d3-a456-426614174000",)),
    "semver": ("compare", ("1.2.0", "1.10.0")), "ini": ("parse", ("[a]\nx=1",)),
    "envfile": ("parse", ("A=1\nB=2",)), "yaml_lite": ("parse", ("name: xvn\ncount: 3",)),
    "xml_lite": ("parse", ("<a><b>hi</b></a>",)), "markdown": ("bold", ("hi",)),
    "json_tools": ("pretty", ({"a": 1},)), "jsonpath": ("get", ({"a": {"b": 2}}, "a.b")),
    "compression": ("ratio", ("hello hello hello",)),
    "dates": ("add_days", ("2026-12-23", 7)), "calendarx": ("quarter", ("2026-12-23",)),
    "durations": ("parse", ("1h30m",)), "timestamps": ("to_date", (0,)),
    "business_days": ("add", ("2026-12-25", 1)), "cron": ("describe", ("0 9 * * 1",)),
    "timezone_tools": ("convert_hour", (12, "WAT", "GMT")), "countdown": ("between", ("2026-12-23", "2026-12-25")),
    "finance": ("compound", (1000, 10, 2)), "loans": ("monthly_payment", (120000, 12, 12)),
    "budgeting": ("fifty_thirty_twenty", (100000,)), "tax": ("vat_add", (1000,)),
    "trading": ("rr", (100, 90, 180)), "indicators": ("sma", ([1, 2, 3, 4], 2)),
    "risk": ("max_drawdown", ([100, 120, 90, 110],)), "portfolio": ("value", ({"a": 2}, {"a": 50})),
    "forex": ("pips_between", (1.1000, 1.1050)), "crypto_math": ("ladder_proceeds", (100,)),
    "naira": ("format", (1500000,)), "nigeria": ("capital", ("Delta",)),
    "ng_phone": ("normalize", ("07037950212",)), "phone_intl": ("is_e164", ("+2347037950212",)),
    "waec": ("credits_count", (["A1", "B3", "F9"],)), "jamb": ("total", ([80, 70, 60, 90],)),
    "url": ("host", ("https://example.com/path?x=1",)), "querystring": ("parse", ("a=1&b=2",)),
    "cookies": ("parse", ("a=1; b=2",)), "headers": ("security_audit", ({"x-frame-options": "DENY"},)),
    "mime": ("from_filename", ("photo.png",)), "user_agent": ("is_mobile", ("Mozilla Android Mobile",)),
    "ipaddr": ("is_private", ("192.168.1.1",)), "cidr": ("host_count", ("192.168.1.0/24",)),
    "ports": ("service", (443,)), "status_codes": ("meaning", (404,)),
    "forms": ("encode", ({"a": "b c"},)), "sitemap": ("parse", ("<urlset><url><loc>https://x.dev/</loc></url></urlset>",)),
    "robots_txt": ("parse", ("User-agent: *\nDisallow: /admin",)),
    "rss": ("parse_titles", ("<rss><channel><item><title>Hi</title></item></channel></rss>",)),
    "jwt_tools": ("sign_hs256", ({"sub": "1"}, "secret")), "oauth_pkce": ("challenge", ("verifier",)),
    "passwords": ("strength", ("CorrectHorse9!",)), "hashing": ("sha256", ("abc",)),
    "otp": ("numeric", (6,)), "totp": ("code", ("JBSWY3DPEHPK3PXP", 1700000000)),
    "tokens": ("api_key", ("xvn",)), "validation": ("email", ("a@b.com",)),
    "sanitise": ("html", ("<b>x</b>",)), "secrets_scan": ("has_secrets", ("key = 'AKIAIOSFODNN7EXAMPLE'",)),
    "paths": ("join", ("a", "b.txt")), "fileinfo": ("exists", (".",)),
    "directory": ("list", (".",)), "archive": ("zip_bytes", ({"a.txt": "hi"},)),
    "environment": ("has", ("PATH",)), "platform_info": ("system", ()),
    "process": ("pid", ()), "logging": ("format", ("info", "hello")),
    "config": ("get", ({"a": {"b": 1}}, "a.b")), "tempfiles": ("unique_name", ("xvn",)),
    "colors": ("hex_to_rgb", ("#ff8000",)), "physics": ("kinetic_energy", (2, 3)),
    "chemistry": ("molar_mass", ("H2O",)), "geography": ("hemisphere", (6.5,)),
    "health": ("bmi", (70, 1.75)), "cooking": ("cups_to_ml", (2,)),
    "music_theory": ("major_scale", ("C",)), "sports": ("league_points", (10, 5)),
    "games": ("coin_flip", ()), "chess": ("material", (["q", "r", "p"],)),
    "sudoku": ("empty_cells", (["530070000"] + ["000000000"] * 8,)),
    "assertions": ("assert_equal", (1, 1)), "testing": ("summary", ({"passed": 2, "total": 3},)),
    "benchmarking": ("bench", (lambda: 1, 5)), "diff": ("similarity", ("abc", "abd")),
    "faker": ("full_name", ()), "retry": ("backoff_delays", (3,)),
    "rate_limit": ("new", (5, 60)), "pagination": ("page", (list(range(25)), 2, 10)),
    "schema": ("is_valid", ({"name": "x"}, {"name": {"type": "string", "required": True}})),
    "feature_flags": ("rollout", ("beta", "user1", 100)), "circuit_breaker": ("new", ()),
    "memoize": ("wrap", (lambda x: x * 2,)), "events": ("new", ()),
    "state_machine": ("new", ("idle", {"idle": {"start": "run"}})),
    "template": ("render", ("Hello {{name}}", {"name": "Warri"})),
    "cli_args": ("parse", (["--name=xvn", "file"],)), "progress": ("bar", (5, 10)),
    "glob_match": ("match", ("*.xvn", "main.xvn")), "ascii_art": ("banner", ("XVN",)),
    "astronomy": ("planets", ()), "weather": ("uv_category", (8,)),
    "currency": ("format", (1000, "NGN")), "email_tools": ("domain", ("a@Example.com",)),
    "name_tools": ("initials", ("Blxkhearted Xvn",)), "zodiac": ("from_date", ("2002-12-07",)),
    "blood": ("can_donate_to", ("O-",)), "sizes": ("shoe_eu_to_us_men", (42,)),
    "barcode": ("card_brand", ("4242424242424242",)), "emoji": ("get", ("fire",)),
    "stdlib": ("count", ()),
}


class TestCatalogue(unittest.TestCase):
    def test_at_least_150_modules(self):
        rows = catalogue()
        self.assertGreaterEqual(len(rows), 150)
        self.assertEqual(len(rows), len({r[0] for r in rows}))  # no duplicates

    def test_every_module_described(self):
        for name, category, description, _ in catalogue():
            self.assertTrue(category, name)
            self.assertGreater(len(description), 10, name)

    def test_smoke_covers_every_new_module(self):
        self.assertEqual(set(SMOKE), set(REGISTRY))

    def test_import_all_and_smoke_call(self):
        for name, (fn_name, args) in SMOKE.items():
            with self.subTest(module=name):
                values = load(name)
                self.assertGreaterEqual(len(values), 3, name)
                self.assertIn("doc", values)
                result = values[fn_name](*args)
                self.assertIsNotNone(result, f"{name}.{fn_name} returned None")

    def test_sandbox_allows_pure_denies_system(self):
        values = load("statistics", sandbox=True)
        self.assertEqual(values["mean"]([1, 2, 3]), 2)
        for unsafe in ("directory", "fileinfo", "process", "environment", "config"):
            self.assertNotIn(unsafe, SANDBOX_SAFE)
            with self.assertRaises(Exception):
                load(unsafe, sandbox=True)

    def test_xvn_source_imports(self):
        interp = Interpreter()
        interp.run_source(
            'import statistics; import slug; import nigeria; import stdlib;'
            'print(statistics.mean([2, 4])); print(slug.make("Hello Warri"));'
            'print(nigeria.capital("Delta")); print(stdlib.count() >= 150);')
        self.assertEqual(interp.output, ["3", "hello-warri", "Asaba", "true"])


class TestCorrectness(unittest.TestCase):
    def test_spot_checks(self):
        self.assertEqual(load("algebra")["quadratic"](1, -5, 6), [2.0, 3.0])
        self.assertEqual(load("statistics")["median"]([3, 1, 2]), 2)
        self.assertEqual(load("number_theory")["prime_factors"](60), [2, 2, 3, 5])
        self.assertEqual(load("trading")["rr"](100, 90, 180), 8)
        self.assertEqual(load("indicators")["sma"]([1, 2, 3, 4], 2), [1.5, 2.5, 3.5])
        self.assertTrue(load("indicators")["engulfing_bullish"](10, 9, 8.5, 10.5))
        self.assertEqual(load("nigeria")["state_count"](), 37)
        self.assertEqual(load("ng_phone")["normalize"]("07037950212"), "+2347037950212")
        self.assertEqual(load("edit_distance")["levenshtein"]("kitten", "sitting"), 3)
        self.assertEqual(load("roman")["from_roman"]("MMXXVI"), 2026)
        self.assertEqual(load("number_words")["to_words"](42), "forty-two")
        jwt = load("jwt_tools")
        token = jwt["sign_hs256"]({"sub": "1"}, "secret")
        self.assertTrue(jwt["verify_hs256"](token, "secret"))
        self.assertFalse(jwt["verify_hs256"](token, "wrong"))
        pw = load("passwords")
        stored = pw["hash"]("hunter2")
        self.assertTrue(pw["verify"]("hunter2", stored))
        self.assertFalse(pw["verify"]("nope", stored))
        arc = load("archive")
        self.assertEqual(arc["unzip_bytes"](arc["zip_bytes"]({"a.txt": "hi"}))["a.txt"], b"hi")
        self.assertEqual(load("crypto_math")["ladder_proceeds"](100), 725.0)
        self.assertEqual(load("stdlib")["describe"]("statistics"),
                         "Mean, median, spread, quantiles, correlation, regression")
        self.assertIn("statistics", load("stdlib")["search"]("median"))


if __name__ == "__main__":
    unittest.main()
