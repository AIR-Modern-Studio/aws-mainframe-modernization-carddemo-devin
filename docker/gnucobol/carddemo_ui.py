import curses
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime

from carddemo_data import ROOT, CardDemoData


WIDTH, HEIGHT = 80, 24
PAGE_SIZE = 12
GREEN, CYAN, WHITE = range(1, 4)
ENTER = ("\n", "\r", curses.KEY_ENTER)
BACK = (curses.KEY_F3, "\x1b")

SCREENS = {
    "signon": ("CC00", "COSGN00C", "COSGN00", "CardDemo Sign-on"),
    "main": ("CM00", "COMEN01C", "COMEN01", "Main Menu"),
    "admin": ("CA00", "COADM01C", "COADM01", "Admin Menu"),
    "account": ("CAVW", "COACTVWC", "COACTVW", "View Account"),
    "cards": ("CCLI", "COCRDLIC", "COCRDLI", "List Credit Cards"),
    "transactions": ("CT00", "COTRN00C", "COTRN00", "List Transactions"),
    "users": ("CU00", "COUSR00C", "COUSR00", "List Users"),
    "batch": ("----", "GnuCOBOL", "BATCH", "Batch Status"),
}
MENUS = {
    "main": {
        "1": ("Account View", "account"),
        "3": ("Credit Card List", "cards"),
        "6": ("Transaction List", "transactions"),
        "90": ("Run GnuCOBOL Batch", "batch"),
    },
    "admin": {
        "1": ("User List (Security)", "users"),
        "90": ("Run GnuCOBOL Batch", "batch"),
        "91": ("Switch to Main Menu", "main"),
    },
}
BILL = (
    "+========================================+",
    "|%%%%%%%  NATIONAL RESERVE NOTE  %%%%%%%%|",
    "|%(1)  THE UNITED STATES OF KICSLAND (1)%|",
    "|%$$              ___       ********  $$%|",
    "|%$    {x}       (o o)                 $%|",
    "|%$     ******  (  V  )      O N E     $%|",
    "|%(1)          ---m-m---             (1)%|",
    "|%%~~~~~~~~~~~ ONE DOLLAR ~~~~~~~~~~~~~%%|",
    "+========================================+",
)


@dataclass
class Field:
    label: str
    y: int
    x: int
    width: int
    numeric: bool = False
    hidden: bool = False
    value: str = ""

    def edit(self, key):
        if key in (curses.KEY_BACKSPACE, "\x08", "\x7f"):
            self.value = self.value[:-1]
        elif key == curses.KEY_DC:
            self.value = ""
        elif (isinstance(key, str) and key.isascii() and len(self.value) < self.width
              and (key.isdigit() if self.numeric else key.isalnum())):
            self.value += key.upper()


class Terminal:
    def __init__(self, window):
        self.window = window
        self.colors = curses.has_colors()
        if self.colors:
            for pair, color in ((GREEN, curses.COLOR_GREEN), (CYAN, curses.COLOR_CYAN),
                                (WHITE, curses.COLOR_WHITE)):
                curses.init_pair(pair, color, curses.COLOR_BLACK)
        window.bkgd(" ", self.attr(GREEN))
        curses.set_escdelay(50)

    def attr(self, color):
        return curses.color_pair(color) if self.colors else 0

    def text(self, y, x, text, color=GREEN, style=0):
        self.window.addnstr(y, x, text, WIDTH - 1 - x, self.attr(color) | style)

    def center(self, y, text, color=WHITE):
        self.text(y, max(0, (WIDTH - len(text)) // 2), text, color)

    def cursor(self, visible):
        try:
            curses.curs_set(int(visible))
        except curses.error:
            pass


class CardDemo:
    def __init__(self, window, data):
        self.term = Terminal(window)
        self.window = window
        self.data = data
        self.user = None
        self.history = []
        self.show("signon")

    def show(self, screen, push=False):
        if push:
            self.history.append(self.screen)
        self.screen = screen
        self.focus = self.page = 0
        self.message = ""
        self.details = []
        self.fields = []
        if screen == "signon":
            self.user = None
            self.fields = [Field("User ID", 18, 42, 8),
                           Field("Password", 19, 42, 8, hidden=True)]
        elif screen in MENUS:
            self.fields = [Field("Please select an option", 17, 33, 2, numeric=True)]
        elif screen == "account":
            self.fields = [Field("Account Number", 5, 21, 11, numeric=True)]

    def footer(self):
        if self.screen == "signon":
            return "Enter=Submit   Tab=Next field   PF3=Exit"
        if self.screen in MENUS or self.screen == "account":
            return "Enter=Submit   PF3=Exit"
        if self.screen == "batch":
            return "PF3=Exit"
        return "PF3=Exit   PF7=Backward   PF8=Forward"

    def draw(self):
        self.window.erase()
        height, width = self.window.getmaxyx()
        if height < HEIGHT or width < WIDTH:
            self.term.cursor(False)
            if width > 1:
                self.window.addnstr(0, 0, "Resize terminal to at least 80x24 (PF3=Exit).",
                                    width - 1)
            self.window.refresh()
            return False
        tran, program, mapset, title = SCREENS[self.screen]
        now = datetime.now()
        self.term.text(0, 0, f"Tran: {tran}", CYAN)
        self.term.text(1, 0, f"Prog: {program}", CYAN)
        self.term.text(0, 61, f"Date: {now:%m/%d/%y}", CYAN)
        self.term.text(1, 61, f"Time: {now:%H:%M:%S}", CYAN)
        self.term.center(1, "AWS Mainframe Modernization")
        self.term.center(3, f"{title} ({mapset})")
        if self.user:
            self.term.text(2, 0, f"User: {self.user.user_id}", CYAN)

        if self.screen == "signon":
            for row, line in enumerate(BILL, 6):
                self.term.center(row, line, GREEN)
            self.term.center(16, "Type your User ID and Password, then press Enter.", CYAN)
        elif self.screen in MENUS:
            for row, (key, (label, _)) in enumerate(MENUS[self.screen].items(), 6):
                self.term.text(row, 9, f"{key:>2}. {label}")
        elif self.screen in ("account", "batch"):
            start = 7 if self.screen == "account" else 5
            for row, line in enumerate(self.details[:22 - start], start):
                self.term.text(row, 2, line, CYAN if line == "Customer Details" else GREEN)
        else:
            self.draw_list()

        for field in self.fields:
            self.term.text(field.y, field.x - len(field.label) - 3, f"{field.label} :", CYAN)
            value = "*" * len(field.value) if field.hidden else field.value
            self.term.text(field.y, field.x, value.ljust(field.width, "_"), GREEN, curses.A_BOLD)
        self.term.text(22, 0, self.message, WHITE, curses.A_BOLD)
        self.term.text(23, 0, self.footer(), CYAN)
        self.term.cursor(bool(self.fields))
        if self.fields:
            field = self.fields[self.focus]
            self.window.move(field.y, field.x + min(len(field.value), field.width - 1))
        self.window.refresh()
        return True

    def list_rows(self):
        if self.screen == "cards":
            return self.data.cards, (("Account Number", 15), ("Card Number", 18),
                                     ("Expiry", 12), ("Active", 6))
        if self.screen == "transactions":
            return self.data.transactions, (("Transaction ID", 17), ("Date", 11),
                                            ("Description", 31), ("Amount", 15))
        return [(user.user_id, user.first, user.last, user.role)
                for user in self.data.users.values()], (("User ID", 10), ("First Name", 22),
                                                       ("Last Name", 22), ("Type", 4))

    def draw_list(self):
        rows, columns = self.list_rows()
        pages = max(1, (len(rows) + PAGE_SIZE - 1) // PAGE_SIZE)
        self.term.text(5, 2, f"Page: {self.page + 1}/{pages}    Records: {len(rows)}", CYAN)
        self.term.text(7, 2, " ".join(f"{label:<{width}}" for label, width in columns), WHITE)
        start = self.page * PAGE_SIZE
        for y, row in enumerate(rows[start:start + PAGE_SIZE], 8):
            self.term.text(y, 2, " ".join(f"{value[:width]:<{width}}"
                                         for value, (_, width) in zip(row, columns)))
        if not rows:
            self.term.text(8, 2, "No records.")

    def submit(self):
        if self.screen == "signon":
            uid, password = self.fields
            self.user = self.data.authenticate(uid.value, password.value)
            password.value = ""
            if self.user:
                self.show("admin" if self.user.role == "A" else "main", push=True)
            else:
                self.message = "Invalid User ID or Password."
                self.focus = 1 if uid.value else 0
        elif self.screen in MENUS:
            choice = self.fields[0]
            option = MENUS[self.screen].get(choice.value.lstrip("0"))
            choice.value = ""
            if not option:
                self.message = "Select an option shown on the menu."
                return
            self.show(option[1], push=True)
            if self.screen == "batch":
                self.run_batch()
        elif self.screen == "account":
            account = self.fields[0].value
            self.details = []
            if len(account) != 11:
                self.message = "Enter an 11-digit Account Number."
            else:
                self.details = self.data.account_details(account) or []
                self.message = "" if self.details else "Account Number not found."

    def run_batch(self):
        self.message = "Running GnuCOBOL batch..."
        self.draw()
        try:
            result = subprocess.run(("bash", ROOT / "docker/gnucobol/run-batch.sh"),
                                    capture_output=True, text=True, check=False)
        except OSError as exc:
            self.message = f"Unable to start batch: {exc.strerror}"
            return
        self.details = (result.stdout + result.stderr).splitlines()[-16:]
        outcome = "completed" if result.returncode == 0 else "failed"
        self.message = f"Batch {outcome} (rc={result.returncode})."

    def run(self):
        while True:
            ready = self.draw()
            key = self.window.get_wch()
            if key in BACK:
                if not self.history:
                    return
                self.show(self.history.pop())
            elif not ready:
                continue
            elif key in ENTER:
                self.submit()
            elif self.fields:
                if key in ("\t", curses.KEY_BTAB, curses.KEY_UP, curses.KEY_DOWN):
                    self.focus = (self.focus + 1) % len(self.fields)
                else:
                    self.fields[self.focus].edit(key)
            elif self.screen in ("cards", "transactions", "users"):
                if key in (curses.KEY_F7, curses.KEY_PPAGE, curses.KEY_F8, curses.KEY_NPAGE):
                    rows, _ = self.list_rows()
                    step = -1 if key in (curses.KEY_F7, curses.KEY_PPAGE) else 1
                    page = self.page + step
                    if 0 <= page and page * PAGE_SIZE < len(rows):
                        self.page, self.message = page, ""
                    else:
                        self.message = "First page." if step < 0 else "Last page."


def main():
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        print("The CardDemo terminal requires a TTY. Use docker run -it.", file=sys.stderr)
        return 2
    try:
        data = CardDemoData()
        curses.wrapper(lambda window: CardDemo(window, data).run())
    except (OSError, ValueError, curses.error) as exc:
        print(f"Unable to run the CardDemo terminal: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
