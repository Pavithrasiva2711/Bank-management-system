import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from datetime import datetime

DB_PATH = "bank.db"

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def init_db():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS accounts (
            account_number INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            pin TEXT NOT NULL,
            balance REAL NOT NULL,
            created_on TEXT,
            is_admin INTEGER DEFAULT 0
        )
    """)
    
    cur.execute("SELECT COUNT(*) FROM accounts")
    if cur.fetchone()[0] == 0:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        seed = [
            (1001, "Pavithra", "1234", 5000.0, now, 0),
            (1002, "Sri", "5678", 3000.0, now, 0),
            (9999, "Admin User", "0000", 0.0, now, 1),
        ]
        cur.executemany(
            "INSERT INTO accounts (account_number, name, pin, balance, created_on, is_admin) VALUES (?, ?, ?, ?, ?, ?)",
            seed
        )

    conn.commit()
    conn.close()

def fetch_account(acc_no):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT account_number, name, pin, balance, created_on, is_admin FROM accounts WHERE account_number = ?", (acc_no,))
    row = cur.fetchone()
    conn.close()
    if not row: return None
    return {
        "account_number": row[0],
        "name": row[1],
        "pin": row[2],
        "balance": row[3],
        "created_on": row[4],
        "is_admin": row[5],
    }

def record_transaction(acc_no, ttype, amount, note=None):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO transactions (account_number, type, amount, date_time, note) VALUES (?, ?, ?, ?, ?)",
        (acc_no, ttype, float(amount), datetime.now().strftime("%Y-%m-%d %H:%M:%S"), note)
    )
    conn.commit()
    conn.close()

class BankApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Bank Login")
        self.root.geometry("380x260")
        self.current = None  
        self.build_login_screen()

    def build_login_screen(self):
        for w in self.root.winfo_children():
            w.destroy()

        title = tk.Label(self.root, text="Welcome to Bank System", font=("Arial", 14, "bold"))
        title.pack(pady=10)

        frm = tk.Frame(self.root)
        frm.pack(pady=5)

        tk.Label(frm, text="Account Number").grid(row=0, column=0, padx=6, pady=6, sticky="e")
        self.entry_acc = tk.Entry(frm)
        self.entry_acc.grid(row=0, column=1, padx=6, pady=6)

        tk.Label(frm, text="PIN").grid(row=1, column=0, padx=6, pady=6, sticky="e")
        self.entry_pin = tk.Entry(frm, show="*")
        self.entry_pin.grid(row=1, column=1, padx=6, pady=6)

        btns = tk.Frame(self.root)
        btns.pack(pady=10)
        tk.Button(btns, text="Login", width=14, command=self.login).grid(row=0, column=0, padx=6)
        tk.Button(btns, text="Create New Account", width=18, command=self.create_account).grid(row=0, column=1, padx=6)

        info = tk.Label(self.root, text="Admin demo → Acc: 9999  PIN: 0000", fg="gray")
        info.pack(pady=4)

    def login(self):
        acc = self.entry_acc.get().strip()
        pin = self.entry_pin.get().strip()
        if not acc.isdigit():
            messagebox.showerror("Error", "Account number must be numeric.")
            return
        acct = fetch_account(int(acc))
        if not acct or acct["pin"] != pin:
            messagebox.showerror("Error", "Invalid account number or PIN.")
            return
        self.current = acct
        self.show_main_window()

    def create_account(self):
        name = simpledialog.askstring("Create Account", "Enter your full name:")
        if not name: return
        pin = simpledialog.askstring("Create Account", "Enter a 4-digit PIN:")
        if not (pin and pin.isdigit() and len(pin) == 4):
            messagebox.showerror("Error", "PIN must be exactly 4 digits.")
            return
        pin2 = simpledialog.askstring("Create Account", "Confirm PIN:")
        if pin != pin2:
            messagebox.showerror("Error", "PINs do not match.")
            return
        initial = simpledialog.askfloat("Create Account", "Initial deposit (>= 0):", minvalue=0.0)
        if initial is None or initial < 0:
            messagebox.showerror("Error", "Invalid deposit amount.")
            return

        conn = get_conn()
        cur = conn.cursor()
        cur.execute("SELECT COALESCE(MAX(account_number), 1000) FROM accounts")
        new_no = cur.fetchone()[0] + 1
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cur.execute(
            "INSERT INTO accounts (account_number, name, pin, balance, created_on, is_admin) VALUES (?, ?, ?, ?, ?, 0)",
            (new_no, name.strip(), pin, float(initial), now)
        )
        conn.commit()
        conn.close()
        record_transaction(new_no, "Open", initial, "Initial deposit")
        messagebox.showinfo("Success", f"Account created!\nYour Account Number: {new_no}")

    def show_main_window(self):
        self.root.title("Bank - Main")
        for w in self.root.winfo_children():
            w.destroy()

        header = tk.Frame(self.root)
        header.pack(fill="x", pady=8)
        tk.Label(header, text=f"Welcome, {self.current['name']}", font=("Arial", 14, "bold")).pack()
        tk.Label(header, text=f"Account No: {self.current['account_number']}  •  Opened: {self.current['created_on']}").pack()

        btns = tk.Frame(self.root)
        btns.pack(pady=12)

        tk.Button(btns, text="Deposit", width=18, command=self.deposit).grid(row=0, column=0, padx=8, pady=6)
        tk.Button(btns, text="Withdraw", width=18, command=self.withdraw).grid(row=0, column=1, padx=8, pady=6)
        tk.Button(btns, text="Transfer", width=18, command=self.transfer).grid(row=1, column=0, padx=8, pady=6)
        tk.Button(btns, text="Check Balance", width=18, command=self.check_balance).grid(row=1, column=1, padx=8, pady=6)
        tk.Button(btns, text="View Passbook", width=18, command=self.view_passbook).grid(row=2, column=0, padx=8, pady=6)
        tk.Button(btns, text="Change PIN", width=18, command=self.change_pin).grid(row=2, column=1, padx=8, pady=6)

        if self.current["is_admin"] == 1:
            tk.Button(btns, text="Admin Panel", width=18, command=self.admin_panel).grid(row=3, column=0, padx=8, pady=6)

        tk.Button(self.root, text="Logout", width=18, command=self.logout).pack(pady=8)

    def deposit(self):
        amt = simpledialog.askfloat("Deposit", "Amount to deposit:", minvalue=0.01)
        if not amt: return
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("UPDATE accounts SET balance = balance + ? WHERE account_number = ?", (float(amt), self.current["account_number"]))
        conn.commit()
        conn.close()
        record_transaction(self.current["account_number"], "Deposit", amt)
        messagebox.showinfo("Success", f"Deposited ₹{amt:.2f}")
        self.refresh_current()

    def withdraw(self):
        amt = simpledialog.askfloat("Withdraw", "Amount to withdraw:", minvalue=0.01)
        if not amt: return
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("SELECT balance FROM accounts WHERE account_number = ?", (self.current["account_number"],))
        bal = cur.fetchone()[0]
        MIN_BAL = 0.0  
        if amt > bal - MIN_BAL:
            conn.close()
            messagebox.showerror("Insufficient Funds", "Not enough balance.")
            return
        cur.execute("UPDATE accounts SET balance = balance - ? WHERE account_number = ?", (float(amt), self.current["account_number"]))
        conn.commit()
        conn.close()
        record_transaction(self.current["account_number"], "Withdraw", amt)
        messagebox.showinfo("Success", f"Withdrawn ₹{amt:.2f}")
        self.refresh_current()

    def transfer(self):
        target = simpledialog.askinteger("Transfer", "Recipient Account Number:")
        if not target: return
        if target == self.current["account_number"]:
            messagebox.showerror("Error", "Cannot transfer to the same account.")
            return
        tgt_acct = fetch_account(target)
        if not tgt_acct:
            messagebox.showerror("Error", "Recipient account not found.")
            return
        amt = simpledialog.askfloat("Transfer", "Amount to transfer:", minvalue=0.01)
        if not amt: return

        conn = get_conn()
        try:
            cur = conn.cursor()
            cur.execute("SELECT balance FROM accounts WHERE account_number = ?", (self.current["account_number"],))
            bal = cur.fetchone()[0]
            if amt > bal:
                conn.close()
                messagebox.showerror("Insufficient Funds", "Not enough balance for transfer.")
                return
            cur.execute("UPDATE accounts SET balance = balance - ? WHERE account_number = ?", (float(amt), self.current["account_number"]))
            cur.execute("UPDATE accounts SET balance = balance + ? WHERE account_number = ?", (float(amt), target))
            conn.commit()
        finally:
            conn.close()

        record_transaction(self.current["account_number"], "Transfer Out", amt, note=f"To {target}")
        record_transaction(target, "Transfer In", amt, note=f"From {self.current['account_number']}")
        messagebox.showinfo("Success", f"Transferred ₹{amt:.2f} to A/C {target}")
        self.refresh_current()

    def check_balance(self):
        self.refresh_current()
        messagebox.showinfo("Balance", f"Current Balance: ₹{self.current['balance']:.2f}")

    def change_pin(self):
        old = simpledialog.askstring("Change PIN", "Enter current PIN:", show="*")
        if old is None: return
        if old != self.current["pin"]:
            messagebox.showerror("Error", "Current PIN is incorrect.")
            return
        new = simpledialog.askstring("Change PIN", "Enter new 4-digit PIN:", show="*")
        if not (new and new.isdigit() and len(new) == 4):
            messagebox.showerror("Error", "PIN must be exactly 4 digits.")
            return
        confirm = simpledialog.askstring("Change PIN", "Confirm new PIN:", show="*")
        if new != confirm:
            messagebox.showerror("Error", "PINs do not match.")
            return
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("UPDATE accounts SET pin = ? WHERE account_number = ?", (new, self.current["account_number"]))
        conn.commit()
        conn.close()
        self.current["pin"] = new
        messagebox.showinfo("Success", "PIN changed successfully.")

    def view_passbook(self):
        win = tk.Toplevel(self.root)
        win.title("Passbook / Transactions")
        win.geometry("600x380")

        cols = ("date_time", "type", "amount", "note")
        tree = ttk.Treeview(win, columns=cols, show="headings")
        for c in cols:
            tree.heading(c, text=c.replace("_", " ").title())
            tree.column(c, width=130 if c != "note" else 200)
        vsb = ttk.Scrollbar(win, orient="vertical", command=tree.yview)
        tree.configure(yscroll=vsb.set)
        tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        conn = get_conn()
        cur = conn.cursor()
        cur.execute("""SELECT date_time, type, amount, COALESCE(note,'')
                       FROM transactions
                       WHERE account_number = ?
                       ORDER BY datetime(date_time) DESC, id DESC""",
                    (self.current["account_number"],))
        rows = cur.fetchall()
        conn.close()
        for r in rows:
            tree.insert("", "end", values=(r[0], r[1], f"₹{float(r[2]):.2f}", r[3]))

    def logout(self):
        self.current = None
        self.root.title("Bank Login")
        self.build_login_screen()

    def refresh_current(self):
        acct = fetch_account(self.current["account_number"])
        if acct:
            self.current = acct

    def admin_panel(self):
        win = tk.Toplevel(self.root)
        win.title("Admin Panel")
        win.geometry("720x420")

        top = tk.Frame(win)
        top.pack(fill="x", pady=6)

        tk.Label(top, text="Search by Acc No or Name:").pack(side="left", padx=6)
        q = tk.Entry(top, width=30)
        q.pack(side="left", padx=6)
        def do_search():
            query = q.get().strip()
            conn = get_conn()
            cur = conn.cursor()
            if query.isdigit():
                cur.execute("""SELECT account_number, name, balance, created_on, is_admin
                               FROM accounts WHERE account_number = ?""", (int(query),))
            else:
                cur.execute("""SELECT account_number, name, balance, created_on, is_admin
                               FROM accounts WHERE name LIKE ?""", (f"%{query}%",))
            rows = cur.fetchall()
            conn.close()
            for i in tree.get_children():
                tree.delete(i)
            for r in rows:
                tree.insert("", "end", values=(r[0], r[1], f"₹{float(r[2]):.2f}", r[3], "Yes" if r[4]==1 else "No"))

        tk.Button(top, text="Search", command=do_search).pack(side="left", padx=6)
        tk.Button(top, text="Show All", command=lambda: self.load_all_accounts(tree)).pack(side="left", padx=6)

        cols = ("account_number","name","balance","created_on","admin")
        tree = ttk.Treeview(win, columns=cols, show="headings")
        for c in cols:
            tree.heading(c, text=c.replace("_"," ").title())
            tree.column(c, width=130 if c!="name" else 180)
        vsb = ttk.Scrollbar(win, orient="vertical", command=tree.yview)
        tree.configure(yscroll=vsb.set)
        tree.pack(side="left", fill="both", expand=True, padx=6, pady=6)
        vsb.pack(side="right", fill="y")

        btns = tk.Frame(win)
        btns.pack(fill="x")
        def delete_selected():
            sel = tree.selection()
            if not sel:
                messagebox.showwarning("Select", "Select a row to delete.")
                return
            acc_no = tree.item(sel[0])["values"][0]
            if acc_no == self.current["account_number"]:
                messagebox.showerror("Error", "You cannot delete the currently logged-in admin.")
                return
            if not messagebox.askyesno("Confirm", f"Delete account {acc_no}? This will remove all its transactions."):
                return
            conn = get_conn()
            cur = conn.cursor()
            cur.execute("DELETE FROM accounts WHERE account_number = ?", (acc_no,))
            conn.commit()
            conn.close()
            tree.delete(sel[0])
            messagebox.showinfo("Deleted", f"Account {acc_no} deleted.")

        tk.Button(btns, text="Delete Selected Account", command=delete_selected).pack(side="left", padx=6, pady=6)

        self.load_all_accounts(tree)

    def load_all_accounts(self, tree):
        for i in tree.get_children():
            tree.delete(i)
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("SELECT account_number, name, balance, created_on, is_admin FROM accounts ORDER BY account_number")
        for r in cur.fetchall():
            tree.insert("", "end", values=(r[0], r[1], f"₹{float(r[2]):.2f}", r[3], "Yes" if r[4]==1 else "No"))
        conn.close()

if __name__ == "__main__":
    init_db()
    root = tk.Tk()
    app = BankApp(root)
    root.mainloop()
