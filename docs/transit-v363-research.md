# Transit V363 — recorded configuration recognition experiment

This branch adds a display-only, offline candidate matcher. It is intentionally not linked into the runtime CAR registry or firmware-selection tables. The caller must provide a separately verified reference of exactly four SHA-256 digests for saved Ford manufacturer software-number records. Role, address metadata, response metadata, bus, subaddress and payload length must all match. Missing evidence or any conflict rejects the match. A positive match represents a single known recorded configuration, not broader model compatibility or driving authorization.

No private recording, VIN, firmware payloads or capture-specific digests are stored in this public fork. Unit-test records are synthetic. The reference remains under the owner's private project.

Run the independent test module from the checkout root:

    python -B -m unittest discover -s opendbc/car/ford/tests -p test_transit_v363_identity.py -v

The current Ford interface, CAN parser, controller, firmware tables, safety model and capability gates are unchanged. No changes to application dependencies are proposed. The matching result cannot be passed as a CAR enum or driving platform. This is a research branch, not an installable vehicle port.
