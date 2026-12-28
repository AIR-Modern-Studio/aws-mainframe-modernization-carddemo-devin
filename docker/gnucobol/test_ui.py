import tempfile
import unittest
from pathlib import Path

from carddemo_data import CardDemoData, amount, load_users, records


class CardDemoDataTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = CardDemoData()

    def test_authentication_and_roles(self):
        self.assertEqual(self.data.authenticate("ADMIN001", "PASSWORD").role, "A")
        self.assertEqual(self.data.authenticate("USER0001", "PASSWORD").role, "U")
        self.assertIsNone(self.data.authenticate("ADMIN001", "WRONGPWD"))
        self.assertIsNone(self.data.authenticate("UNKNOWN1", "PASSWORD"))
        self.assertIsNone(self.data.authenticate("", ""))

    def test_account_joins_customer(self):
        details = self.data.account_details("00000000001")
        self.assertIn("Customer Details", details)
        self.assertTrue(any(row.startswith("Customer ID:") for row in details))
        self.assertIsNone(self.data.account_details("99999999999"))

    def test_list_records_and_amounts(self):
        self.assertEqual(len(self.data.cards), 50)
        self.assertEqual(len(self.data.transactions), 300)
        self.assertEqual(len(self.data.users), 10)
        self.assertEqual(amount("0000001234E"), "123.45")
        self.assertEqual(amount("0000001234N"), "-123.45")
        self.assertEqual(amount("0000000000{"), "0.00")

    def test_empty_and_malformed_records(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.txt"
            path.write_bytes(b"")
            self.assertEqual(list(records(path, 5)), [])
            path.write_bytes(b"12345\r\n123\n")
            self.assertEqual(list(records(path, 5, short_width=3)), ["12345", "123"])
            with self.assertRaisesRegex(ValueError, "invalid record length"):
                list(records(path, 5))

    def test_missing_empty_and_unterminated_user_data(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "users.jcl"
            path.write_bytes(b"//SYSUT1 DD *\n/*\n")
            self.assertEqual(list(load_users(path)), [])
            path.write_bytes(b"//SYSUT1 DD *\n")
            with self.assertRaisesRegex(ValueError, "unterminated"):
                list(load_users(path))
            path.write_bytes(b"")
            with self.assertRaisesRegex(ValueError, "missing SYSUT1"):
                list(load_users(path))


if __name__ == "__main__":
    unittest.main()
