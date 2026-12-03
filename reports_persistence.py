import account_management as account
import records
import transaction_history
from ui_helpers import print_divider,print_error,GREEN,RESET
from login_access_control import is_branch_manager
records.audit_log
transaction_history.transactions

ACCOUNTS_FILE = "accounts.txt"
TRANSACTIONS_FILE = "transactions.txt"
AUDIT_FILE = "audit.txt"
STAFF_FILE = "staff.txt"


def reports_menu(staff, staff_directory=None):
    # manager only
    if not is_branch_manager(staff):
        print_error("ACCESS DENIED: This module requires Branch Manager privileges.")
        return

    running = True
    #TODO:Create menu in helper ui and replace with this
    while running:
        print_divider()
        print("SecureBank - Reports & Data Persistence")
        print_divider()
        print("1. Save All Data")
        print("2. Load All Data")
        print("3. Account Type Distribution")
        print("4. Interest & Overdraft Fee Summary")
        print("5. Audit Trail (Freeze/Close History)")
        print("6. Return to Main Menu")
        print_divider()
        choice = input("Select an option: ").strip()

        if choice == "1":
            save_all_data(staff_directory)
        elif choice == "2":
            load_all_data(staff_directory)
        elif choice == "3":
            account_type_distribution()
        elif choice == "4":
            interest_and_fee_summary()
        elif choice == "5":
            show_audit_trail()
        elif choice == "6":
            running = False
        else:
            print_error("Invalid option. Please enter 1-6.")

def save_all_data(staff_directory=None):
    try:
        # accounts
        with open(ACCOUNTS_FILE, "w") as file:
            for number in account.all_accounts:
                a = account.all_accounts[number]
                name = a["holder_name"].replace("|", "/")      # | is our separator
                file.write(f"{number}|{name}|{a['acc_type']}|{a['balance']}|{a['status']}|"
                           f"{a['interest_rate']}|{a['min_balance']}|{a['overdraft_limit']}|"
                           f"{a['term_days']}|{a['maturity_date']}\n")

        # transactions (to accomodate transaction_history created)
        with open(TRANSACTIONS_FILE, "w") as file:
            for entry in transaction_history.transactions:
                file.write(
                    f"{entry['date']}|{entry['account_number']}|"
                    f"{entry['type']}|{entry['amount']}|"
                    f"{entry['balance_after']}|{entry['description']}\n"
                )

        # audit trail
        with open(AUDIT_FILE, "w") as file:
            for entry in records.audit_log:
                who = entry[1].replace("|", "/")
                file.write(f"{entry[0]}|{who}|{entry[2]}|{entry[3]}\n")

        # staff (only if we were given the staff dictionary)
        if staff_directory is not None:
            with open(STAFF_FILE, "w") as file:
                for username in staff_directory:
                    person = staff_directory[username]
                    file.write(f"{username}|{person['password']}|{person['name']}|{person['role']}\n")

    except OSError:
        print_error("ERROR: Could not save the data.")
        return False

    print(f"{GREEN}✔ Data saved.{RESET}")
    return True

def read_file(filename, field_count):
    # reads a file and returns a list of lines, each one split into its fields
    rows = []
    line_number = 0
    with open(filename, "r") as file:
        for line in file:
            line_number = line_number + 1
            line = line.strip()
            if line != "":
                parts = line.split("|")
                if len(parts) != field_count:
                    raise ValueError(f"'{filename}' is incomplete (problem on line {line_number})")
                rows.append(parts)
    return rows

def load_accounts_file():
    # makes a NEW dictionary, memory is not touched yet
    loaded = {}
    for parts in read_file(ACCOUNTS_FILE, 10):
        if "-" not in parts[0]:
            raise ValueError(f"'{ACCOUNTS_FILE}' has a bad account number ({parts[0]})")
        if parts[2] not in ("Savings", "Checking", "TimeDeposit"):
            raise ValueError(f"'{ACCOUNTS_FILE}' has an unknown account type ({parts[2]})")
        if parts[4] not in ("Active", "Frozen", "Closed"):
            raise ValueError(f"'{ACCOUNTS_FILE}' has an unknown status ({parts[4]})")

        # float() and int() give a ValueError if the text isn't a number
        loaded[parts[0]] = {
            "holder_name": parts[1],
            "acc_type": parts[2],
            "balance": float(parts[3]),
            "status": parts[4],
            "interest_rate": float(parts[5]),
            "min_balance": float(parts[6]),
            "overdraft_limit": float(parts[7]),
            "term_days": int(parts[8]),
            "maturity_date": parts[9],
        }
    return loaded

def load_transactions_file(loaded_accounts):
    loaded = []

    for parts in read_file(TRANSACTIONS_FILE, 6):

        if parts[1] not in loaded_accounts:
            raise ValueError(
                f"'{TRANSACTIONS_FILE}' has a transaction for an unknown account ({parts[1]})"
            )

        loaded.append({
            "date": parts[0],
            "account_number": parts[1],
            "type": parts[2],
            "amount": float(parts[3]),
            "balance_after": float(parts[4]),
            "description": parts[5]
        })

    return loaded


def load_audit_file(loaded_accounts):
    loaded = []
    for parts in read_file(AUDIT_FILE, 4):
        if parts[2] not in loaded_accounts:
            raise ValueError(f"'{AUDIT_FILE}' has an entry for an unknown account ({parts[2]})")
        loaded.append((parts[0], parts[1], parts[2], parts[3]))
    return loaded


def load_staff_file():
    loaded = {}
    for parts in read_file(STAFF_FILE, 4):
        loaded[parts[0]] = {"password": parts[1], "name": parts[2], "role": parts[3]}
    return loaded


def load_all_data(staff_directory=None):
    # step 1: read and check every file into new variables
    try:
        new_accounts = load_accounts_file()
        new_transactions = load_transactions_file(new_accounts)
        new_audit = load_audit_file(new_accounts)
        new_staff = {}
        if staff_directory is not None:
            new_staff = load_staff_file()
    except FileNotFoundError as error:
        print_error(f"ERROR: '{error.filename}' not found or incomplete.")
        print("  Load aborted to protect existing in-memory data.")
        return False
    except ValueError as error:
        print_error(f"ERROR: {error}")
        print("  Load aborted to protect existing in-memory data.")
        return False
    except OSError:
        print_error("ERROR: Could not read the files.")
        print("  Load aborted to protect existing in-memory data.")
        return False

    # step 2: all files were ok so now we replace what's in memory
    account.all_accounts.clear()
    account.all_accounts.update(new_accounts)
    transaction_history.transactions.clear()
    transaction_history.transactions.extend(new_transactions)
    records.audit_log.clear()
    records.audit_log.extend(new_audit)
    if staff_directory is not None:
        staff_directory.clear()
        staff_directory.update(new_staff)

    # new account numbers should continue after the highest one we loaded
    for number in new_accounts:
        sequence = int(number.split("-")[1])
        if sequence >= account.next_sequence:
            account.next_sequence = sequence + 1

    print(f"{GREEN}✔ Data loaded: {len(new_accounts)} accounts, {len(new_transactions)} transactions.{RESET}")
    return True


def startup_load(staff_directory=None):
    try:
        with open(ACCOUNTS_FILE, "r") as file:
            pass
    except FileNotFoundError:
        print("No saved data found. Starting fresh (first run).")
        return

    if load_all_data(staff_directory) == False:
        print("Starting with empty data instead.")


# reports
def account_type_distribution():
    if len(account.all_accounts) == 0:
        print_error("No accounts on file yet.")
        return

    # a set only keeps unique values, so each type shows up once
    types_on_file = set()
    for number in account.all_accounts:
        types_on_file.add(account.all_accounts[number]["acc_type"])

    print("- Account Type Distribution -")
    print(f"Types on File: {types_on_file}")

    for type_name in sorted(types_on_file):
        count = 0
        total = 0.0
        for number in account.all_accounts:
            if account.all_accounts[number]["acc_type"] == type_name:
                count = count + 1
                total = total + account.all_accounts[number]["balance"]
        print(f"{type_name:<12}: {count} accounts | PHP {total:,.2f}")


def interest_and_fee_summary():
    if len(account.all_accounts) == 0:
        print_error("No accounts on file yet.")
        return

    print("- Interest & Overdraft Fee Summary -")
    total_interest = 0.0
    total_fees = 0.0

    for number in account.all_accounts:
        interest = 0.0
        fees = 0.0
        # go through the history and add up this account's interest and fees
        for entry in transaction_history.transactions:
            if entry["account_number"] == number:

                if entry["type"] == "Interest":
                    interest = interest + entry["amount"]

                elif entry["type"] == "Overdraft Fee":
                    fees = fees + entry["amount"]
        print(f"{number} | Interest: PHP {interest:,.2f} | Overdraft fees: PHP {fees:,.2f}")
        total_interest = total_interest + interest
        total_fees = total_fees + fees

    print_divider()
    print(f"Total interest posted: PHP {total_interest:,.2f}")
    print(f"Total overdraft fees : PHP {total_fees:,.2f}")


def show_audit_trail():
    print("- Audit Trail (Freeze/Close History) -")
    if len(records.audit_log) == 0:
        print("No freeze/close actions yet.")
        return

    for entry in records.audit_log:
        print(f"{entry[0]} | {entry[1]} | {entry[2]} | {entry[3]}")

