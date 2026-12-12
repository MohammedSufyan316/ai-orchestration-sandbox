import unittest

from src.rights_policy import evaluate_asset_rights


class EvaluateAssetRightsTests(unittest.TestCase):
    def valid_asset(self, **overrides):
        asset = {
            "rights_status": "verified",
            "license_type": "licensed",
            "evidence_id": "evidence-123",
            "evidence_url": "https://example.com/evidence/123",
        }
        asset.update(overrides)
        return asset

    def test_accepts_each_supported_license(self):
        for license_type in ("public_domain", "cc0", "cc_by", "licensed"):
            with self.subTest(license_type=license_type):
                asset = self.valid_asset(license_type=license_type)
                if license_type == "cc_by":
                    asset["attribution"] = "Creator Name"
                self.assertEqual(
                    evaluate_asset_rights(asset), {"eligible": True, "reasons": []}
                )

    def test_requires_non_empty_evidence_id(self):
        for evidence_id in (None, "", "   "):
            with self.subTest(evidence_id=evidence_id):
                result = evaluate_asset_rights(self.valid_asset(evidence_id=evidence_id))
                self.assertFalse(result["eligible"])
                self.assertIn("Evidence ID", result["reasons"][0])

    def test_requires_valid_http_or_https_url(self):
        for evidence_url in (
            None,
            "",
            "ftp://example.com/file",
            "https:///missing-host",
            "https://exa mple.com",
            "https://[invalid",
            "https://example.com:99999/file",
        ):
            with self.subTest(evidence_url=evidence_url):
                result = evaluate_asset_rights(self.valid_asset(evidence_url=evidence_url))
                self.assertFalse(result["eligible"])
                self.assertTrue(any("Evidence URL" in reason for reason in result["reasons"]))

    def test_requires_attribution_for_cc_by(self):
        for attribution in (None, "", "  "):
            with self.subTest(attribution=attribution):
                result = evaluate_asset_rights(
                    self.valid_asset(license_type="cc_by", attribution=attribution)
                )
                self.assertFalse(result["eligible"])
                self.assertTrue(any("Attribution" in reason for reason in result["reasons"]))

    def test_pending_and_rejected_statuses_fail_closed(self):
        for status in ("pending", "rejected"):
            with self.subTest(status=status):
                result = evaluate_asset_rights(self.valid_asset(rights_status=status))
                self.assertFalse(result["eligible"])
                self.assertTrue(any("verified" in reason for reason in result["reasons"]))

    def test_unknown_license_type_fails_closed(self):
        result = evaluate_asset_rights(self.valid_asset(license_type="custom"))
        self.assertFalse(result["eligible"])
        self.assertTrue(any("License type" in reason for reason in result["reasons"]))

    def test_malformed_or_missing_rights_information_fails_closed(self):
        for asset in (
            {},
            {"rights_status": "verified"},
            {"rights_status": ["verified"], "license_type": "licensed"},
            None,
        ):
            with self.subTest(asset=asset):
                result = evaluate_asset_rights(asset)
                self.assertIs(result["eligible"], False)
                self.assertIsInstance(result["reasons"], list)
                self.assertTrue(result["reasons"])
                self.assertEqual(set(result), {"eligible", "reasons"})

    def test_invalid_input_types_fail_closed(self):
        for asset in (None, "asset", 7, [], ("rights_status", "verified")):
            with self.subTest(asset=asset):
                result = evaluate_asset_rights(asset)
                self.assertEqual(
                    result,
                    {"eligible": False, "reasons": ["Asset must be a dictionary."]},
                )


if __name__ == "__main__":
    unittest.main()
