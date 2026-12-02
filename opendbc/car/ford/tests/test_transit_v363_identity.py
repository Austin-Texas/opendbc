"""Synthetic data tests — not actual vehicle compatibility tests."""
from hashlib import sha256
from types import SimpleNamespace
import unittest

from opendbc.car.ford.transit_v363_identity import F188_METADATA_TAG, ROLES, match_recorded_transit


def payload(role):
  return ("synthetic:" + role).encode().ljust(24, b"!")


def reference():
  return {role: sha256(payload(role)).hexdigest() for role in ROLES}


def record(role, **kwargs):
  address, response_address = ROLES[role]
  fields = dict(ecu=role, brand="ford", address=address, responseAddress=response_address,
                subAddress=0, bus=0, logging=False, request=[F188_METADATA_TAG],
                fwVersion=payload(role))
  fields.update(kwargs)
  return SimpleNamespace(**fields)


class TestTransitResearchIdentity(unittest.TestCase):
  def test_all_four_exact_match_only_yields_display_identity(self):
    result = match_recorded_transit([record(role) for role in ROLES], reference())
    self.assertEqual(result.status, "matched_recorded_configuration")
    self.assertEqual(result.display_name, "Ford Transit V363 (2023) — research identity")
    self.assertFalse(result.driving_authorized)

  def test_any_missing_role(self):
    for missing in ROLES:
      with self.subTest(missing=missing):
        result = match_recorded_transit([record(role) for role in ROLES if role != missing], reference())
        self.assertEqual(result.status, "incomplete_evidence")
        self.assertIsNone(result.display_name)

  def test_unrelated_or_newer_firmware_is_not_a_match(self):
    for role in ROLES:
      with self.subTest(role=role):
        rows = [record(r) if r != role else record(r, fwVersion=b"X" * 24) for r in ROLES]
        result = match_recorded_transit(rows, reference())
        self.assertEqual(result.status, "conflicting_evidence")
        self.assertIsNone(result.display_name)

  def test_conflicting_record_overrides_match(self):
    rows = [record(role) for role in ROLES] + [record("eps", fwVersion=b"Y" * 24)]
    result = match_recorded_transit(rows, reference())
    self.assertEqual(dict(result.role_states)["eps"], "conflict")
    self.assertFalse(result.driving_authorized)

  def test_wrong_address_or_bus_is_conflict(self):
    for change in (dict(address=1), dict(responseAddress=1), dict(bus=1), dict(subAddress=1)):
      with self.subTest(change=change):
        result = match_recorded_transit([record("eps", **change)], reference())
        self.assertEqual(result.status, "conflicting_evidence")

  def test_wrong_brand_logging_or_non_f188_is_not_evidence(self):
    for change in (dict(brand="other"), dict(logging=True), dict(request=[b"other"])):
      with self.subTest(change=change):
        result = match_recorded_transit([record("eps", **change)], reference())
        self.assertEqual(result.status, "incomplete_evidence")

  def test_invalid_reference_rejected(self):
    for digests in ({}, {"eps": "a"*64}, {role: "not-a-digest" for role in ROLES}):
      with self.subTest(digests=digests), self.assertRaises(ValueError):
        match_recorded_transit([], digests)

  def test_bounded_evidence(self):
    with self.assertRaises(ValueError):
      match_recorded_transit([record("eps")] * 129, reference())

  def test_result_does_not_echo_digests_or_bytes(self):
    result = str(match_recorded_transit([record("eps")], reference()))
    self.assertNotIn("synthetic:", result)
    self.assertNotIn(reference()["eps"], result)
