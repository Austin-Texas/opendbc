"""Offline, display-only recognition of a recorded Transit V363 configuration.

The trusted four firmware digests must be provided by the analyst from a
separate capture-derived reference. This module does not register a CAR,
alter CarParams, create CAN requests, select a controller or authorize driving.
"""
from dataclasses import dataclass
from hashlib import sha256
import re
from typing import Mapping, Sequence


# Standard Ford saved firmware roles and address metadata.
ROLES = {
  "eps": (0x730, 0x738),
  "abs": (0x760, 0x768),
  "fwdCamera": (0x706, 0x70E),
  "fwdRadar": (0x764, 0x76C),
}
# Tag for interpreting request metadata already present in a saved record.
F188_METADATA_TAG = bytes.fromhex("22f188")
MAX_RECORDS = 128
PAYLOAD_LENGTH = 24


@dataclass(frozen=True)
class TransitIdentity:
  status: str
  role_states: tuple[tuple[str, str], ...]

  @property
  def display_name(self) -> str | None:
    if self.status == "matched_recorded_configuration":
      return "Ford Transit V363 (2023) — research identity"
    return None

  @property
  def driving_authorized(self) -> bool:
    return False


def match_recorded_transit(records: Sequence, expected_digests: Mapping[str, str]) -> TransitIdentity:
  """Compare only saved, non-logging F188 records with a trusted offline reference.

  A positive result describes a single recorded configuration. It does not
  establish firmware compatibility, manufacturing year from ECU versions,
  platform-wide coverage, or safe steering. No identifier enters the native
  OpenDBC platform selection path.
  """
  if set(expected_digests) != set(ROLES) or any(
    not isinstance(digest, str) or re.fullmatch(r"[0-9a-f]{64}", digest) is None
    for digest in expected_digests.values()
  ):
    raise ValueError("Require all four trusted SHA-256 reference digests")
  if len(records) > MAX_RECORDS:
    raise ValueError("Too many saved firmware records")

  matches: set[str] = set()
  conflicts: set[str] = set()
  for record in records:
    role = str(record.ecu)
    if role not in ROLES or record.brand != "ford":
      continue
    try:
      requests = record.request
      if not 0 < len(requests) <= 8:
        continue
      final = requests[len(requests) - 1]
      if len(final) != 3 or bytes(final) != F188_METADATA_TAG or record.logging:
        continue
      address, response_address = ROLES[role]
      if (record.address != address or record.responseAddress != response_address
          or record.subAddress != 0 or record.bus != 0
          or len(record.fwVersion) != PAYLOAD_LENGTH):
        conflicts.add(role)
        continue
      if sha256(bytes(record.fwVersion)).hexdigest() != expected_digests[role]:
        conflicts.add(role)
      else:
        matches.add(role)
    except (AttributeError, TypeError, ValueError, IndexError):
      conflicts.add(role)

  role_states = tuple(
    (role, "conflict" if role in conflicts else "exact_match" if role in matches else "missing")
    for role in sorted(ROLES)
  )
  if conflicts:
    status = "conflicting_evidence"
  elif matches == set(ROLES):
    status = "matched_recorded_configuration"
  else:
    status = "incomplete_evidence"
  return TransitIdentity(status, role_states)
