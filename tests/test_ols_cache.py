import unittest
from unittest.mock import AsyncMock, MagicMock, patch

import aiohttp

from app.validation.unified_validator import UnifiedFAANGValidator


class OlsRecoveryTest(unittest.IsolatedAsyncioTestCase):
    term = "LBO:0000358"
    record = {"Breed": "Duroc", "Breed Term Source ID": "LBO_0000358"}
    hit = {"_embedded": {"terms": [{"obo_id": term, "label": "Duroc"}]}}

    async def check_recovery(self, failed_responses):
        validator = UnifiedFAANGValidator()
        organism = validator.sample_validators["organism"]
        data = {"organism": [self.record, self.record]}

        with patch.object(aiohttp.ClientSession, "get") as get:
            response = MagicMock()
            get.return_value.__aenter__.return_value = response
            response.json = AsyncMock(side_effect=[*failed_responses, self.hit])

            await validator.prefetch_all_ontology_terms_async("sample", data)
            _, errors = organism.validate_single_record(self.record)
            self.assertIn("Breed Term Source ID", errors["field_errors"])
            self.assertNotIn("Breed", errors["field_errors"])

            for _ in range(2):
                await validator.prefetch_all_ontology_terms_async("sample", data)
                _, errors = organism.validate_single_record(self.record)
                self.assertNotIn("Breed Term Source ID", errors["field_errors"])
                self.assertNotIn("Breed", errors["field_errors"])

            self.assertEqual(get.call_count, len(failed_responses) + 1)

    async def test_recovers_after_empty_exact_lookup_and_search(self):
        await self.check_recovery([{"_embedded": {"terms": []}}, {"response": {"docs": []}}])

    async def test_recovers_after_service_error(self):
        await self.check_recovery([aiohttp.ClientConnectionError("connection lost")])

    def test_blank_breed_id_still_reported(self):
        organism = UnifiedFAANGValidator().sample_validators["organism"]
        for record in ({"Breed": "Duroc"}, {"Breed": "Duroc", "Breed Term Source ID": " "}):
            with self.subTest(record=record):
                _, errors = organism.validate_single_record(record)
                self.assertIn("is missing", errors["field_errors"]["Breed"][0])
