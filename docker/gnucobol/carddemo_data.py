from dataclasses import dataclass, field
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def records(path, width, short_width=None):
    with path.open(encoding="ascii") as source:
        for number, line in enumerate(source, 1):
            row = line.rstrip("\n")
            if len(row) not in (width, short_width):
                raise ValueError(f"{path.name}:{number}: invalid record length")
            yield row


def amount(field):
    digit = field[-1]
    if digit in "{ABCDEFGHI":
        cents = int(field[:-1] + str("{ABCDEFGHI".index(digit)))
    elif digit in "}JKLMNOPQR":
        cents = -int(field[:-1] + str("}JKLMNOPQR".index(digit)))
    else:
        cents = int(field)
    sign = "-" if cents < 0 else ""
    whole, fraction = divmod(abs(cents), 100)
    return f"{sign}{whole:,}.{fraction:02d}"


@dataclass(frozen=True)
class User:
    user_id: str
    first: str
    last: str
    password: str = field(repr=False)
    role: str


def load_users(path):
    with path.open(encoding="ascii") as source:
        for line in source:
            if line.split() == ["//SYSUT1", "DD", "*"]:
                break
        else:
            raise ValueError(f"{path.name}: missing SYSUT1 user data")
        for line in source:
            if line.rstrip() == "/*":
                return
            row = line.rstrip("\n")
            if not 57 <= len(row) <= 80 or row[56] not in "AU":
                raise ValueError(f"{path.name}: invalid user record")
            yield User(row[:8].strip(), row[8:28].strip(), row[28:48].strip(),
                       row[48:56].strip(), row[56])
        raise ValueError(f"{path.name}: unterminated SYSUT1 user data")


class CardDemoData:
    def __init__(self, directory=ROOT / "app/data/ASCII",
                 user_jcl=ROOT / "app/jcl/DUSRSECJ.jcl"):
        self.accounts = {row[:11]: row for row in records(directory / "acctdata.txt", 300)}
        self.customers = {row[:9]: row for row in records(directory / "custdata.txt", 500)}
        self.xrefs = {}
        for row in records(directory / "cardxref.txt", 50, short_width=36):
            self.xrefs.setdefault(row[25:36], set()).add(row[16:25])
        self.cards = [
            (row[16:27], row[:16], row[80:90], row[90])
            for row in records(directory / "carddata.txt", 150)
        ]
        self.transactions = [
            (row[:16], row[278:288], row[32:132].strip(), amount(row[132:143]))
            for row in records(directory / "dailytran.txt", 350)
        ]
        self.users = {user.user_id: user for user in load_users(user_jcl)}

    def authenticate(self, user_id, password):
        user = self.users.get(user_id)
        return user if user and user.password == password else None

    def account_details(self, account_id):
        row = self.accounts.get(account_id)
        if row is None:
            return None
        lines = [
            f"Active: {row[11]}      Opened: {row[48:58]}      Expiry: {row[58:68]}",
            f"Current Balance:   {amount(row[12:24]):>16}   Reissue: {row[68:78]}",
            f"Credit Limit:      {amount(row[24:36]):>16}   Group:   {row[112:122].strip()}",
            f"Cash Credit Limit: {amount(row[36:48]):>16}",
            f"Cycle Credit:      {amount(row[78:90]):>16}",
            f"Cycle Debit:       {amount(row[90:102]):>16}",
            "",
            "Customer Details",
        ]
        customers = [self.customers[cid] for cid in sorted(self.xrefs.get(account_id, ()))
                     if cid in self.customers]
        if not customers:
            lines.append("No linked customer record.")
        for customer in customers:
            name = " ".join(part.strip() for part in (customer[9:34], customer[34:59],
                                                      customer[59:84]) if part.strip())
            lines.extend((
                f"Customer ID: {customer[:9]}   {name}",
                f"Address: {customer[84:134].strip()}",
                f"Location: {customer[234:236]} {customer[236:239]} {customer[239:249].strip()}",
                f"Phone: {customer[249:264].strip()}",
            ))
        return lines
