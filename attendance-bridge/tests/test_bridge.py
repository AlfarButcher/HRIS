import pathlib
import tempfile
import unittest

from bridge import Outbox, drain, event_from_log


class BridgeTest(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.path = pathlib.Path(self.directory.name) / "outbox.sqlite3"
        self.log = {"native_id": "42", "external_id": "0042", "occurred_at": "2026-12-25 08:00:00"}
        self.event = event_from_log("unit-a", self.log)

    def tearDown(self):
        self.directory.cleanup()

    def test_identity_preserves_zeroes_and_is_unit_specific(self):
        self.assertEqual(self.event["external_id"], "0042")
        self.assertEqual(self.event, event_from_log("unit-a", self.log))
        self.assertNotEqual(self.event, event_from_log("unit-b", self.log))

    def test_retry_and_restart_do_not_duplicate(self):
        outbox = Outbox(self.path)
        outbox.enqueue([self.event, self.event])
        drain(outbox, "", "", lambda *_: ("pending", "offline", 0))
        self.assertEqual(outbox.counts(), {"pending": 1})
        outbox.db.close()
        outbox = Outbox(self.path)
        outbox.db.execute("UPDATE outbox SET next_retry_at=0")
        outbox.db.commit()
        drain(outbox, "", "", lambda *_: ("sent", None, 0))
        outbox.enqueue([self.event])
        self.assertEqual(outbox.counts(), {"sent": 1})
        outbox.db.close()

    def test_review_blocks_later_punch_for_same_employee(self):
        outbox = Outbox(self.path)
        later = event_from_log("unit-a", {**self.log, "native_id": "43", "occurred_at": "2026-12-25 17:00:00"})
        outbox.enqueue([later, self.event])
        drain(outbox, "", "", lambda *_: ("review", "unknown mapping", 0))
        self.assertEqual(outbox.counts(), {"pending": 1, "review": 1})
        self.assertIsNone(outbox.first())
        outbox.requeue(self.event["external_event_id"])
        drain(outbox, "", "", lambda *_: ("sent", None, 0))
        self.assertEqual(outbox.counts(), {"sent": 2})
        outbox.db.close()

    def test_conflicting_native_id_is_rejected(self):
        outbox = Outbox(self.path)
        outbox.enqueue([self.event])
        with self.assertRaises(ValueError):
            outbox.enqueue([event_from_log("unit-a", {**self.log, "external_id": "42"})])
        outbox.db.close()


if __name__ == "__main__":
    unittest.main()
