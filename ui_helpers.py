#Purpose of this file is for anything design related needed by the whole file

#Color for ui can be called by the rest of the file
RED = "\033[38;5;196m"
GREEN = "\033[38;5;46m"
YELLOW = "\033[38;5;226m"
PURPLE = "\033[38;5;129m"
BOLD = "\033[1m"
RESET = "\033[0m"


ui_design_width = 50

def print_header(title):
    """Print a centered title between two divider lines."""
    print("=" * ui_design_width)
    print(title.center(ui_design_width))
    print("=" * ui_design_width)

def print_divider():
    """Print a single divider line."""
    print("-" * ui_design_width)

def print_main_menu():
    """Print the main menu options."""
    print_header("MAIN MENU")
    print("1. Account Management")
    print("2. Deposit / Withdrawal")
    print("3. Fund Transfer")
    print("4. Statements and Interest")
    print("5. Reports & Persistence (Manager only)")
    print("6. Log Out")

def print_main_menu_account_management():
    """Prints full main menu for account management module"""
    print_header("SecureBank - Account Management")
    print("1. Create New Account")
    print("2. View Account Details")
    print("3. Search Accounts")
    print("4. Freeze / Close Account")
    print("5. Return to Main Menu")

def print_main_menu_deposit_withdrawal():
    """Prints full main menu for deposit withdrawal module"""
    print_header("SecureBank - Deposit / Withdrawal")
    print("1. Deposit")
    print("2. Withdrawal")
    print("3. Return to Main Menu")

def print_main_menu_fund_transfer():
    """Prints full main menu for fund transfer module"""
    print_header("SecureBank - Fund Transfer")
    print("1. Internal Transfer (Secure Bank to Secure Bank)")
    print("2. Interbank Transfer (External Bank)")
    print("3. Return to Main Menu")

def print_main_menu_statements():
    """Prints full main menu for statements module"""
    print_header("SecureBank - Statements and Interest Posting")
    print("1. View Statement (Filtered)")
    print("2. Run Monthly Interest Posting")
    print("3. Return to Main Menu")

def print_main_menu_reports():
    """Prints full main menu for reports and persistence module"""
    print_header("SecureBank - Reports & Persistence")
    print("1. Save All Data")
    print("2. Load All Data")
    print("3. Account Type Distribution")
    print("4. Interest & Overdraft Fee Summary")
    print("5. Audit Trail (Freeze/Close History)")
    print("6. Return to Main Menu")

def is_valid_amount(text):
    text = text.strip()
    if text == "":
        return False
    if text.replace(".", "", 1).isdigit() == False:
        return False
    if float(text) <= 0:
        return False
    return True

def ask_yes_no(prompt):
    while True:
        answer = input(prompt).strip().lower()
        if answer == "y":
            return True
        if answer == "n":
            return False
        print_error("Please type y or n.")

def print_success(message):
    print(f"{GREEN}{BOLD}✔ {message}{RESET}")

def print_green(message):
    print(f"{GREEN}{BOLD}{message}{RESET}")


def print_error(message):
    print(f"{RED}{BOLD}✖ ERROR: {message} {RESET}")
