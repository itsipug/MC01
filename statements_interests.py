from ui_helpers import print_main_menu_statements, print_divider, print_error, print_success
import account_management as acct
import transaction_history as history
from datetime import date

valid_types = ("Deposit", "Withdrawal", "Interest", "Transfer", "All")
statement_row_limit = 10
table_width = 54
no_start_date = "0000-00-00" #Used for sorting by date and user doesnt use range
no_end_date = "9999-99-99"

def statements_interests():
    while True:
        print_main_menu_statements()
        print_divider()

        choice = input("Enter your choice: ").strip()

        match choice:
            case "1":
                view_statements()
            case "2":
                monthly_interests_post()
            case "3":
                break
            case _:
                print("Invalid Choice")



def view_statements():
    # Check if there's a created account (acct.find_account already asks for user input)
    account_number = acct.find_account()
    if account_number == "":
        return  # find_account already printed the reason

    # Does account exist?
    if account_number not in acct.all_accounts:
        print_error("Account not found")
        return

    # Retrieve account information
    account = acct.all_accounts[account_number]

    # Retrieve transactions belonging to this account
    account_rows = history.get_account_transactions(account_number)

    # Transaction type filter
    while True:
        chosen_type = input("Filter by type (Deposit/Withdrawal/Transfer/Interest/All): ").strip().title()
        if chosen_type in valid_types:  # Checks if type inputted by user matches with valid types
            break
        print_error("Invalid Type")

    start_date, end_date = ask_date_range()  # Asks user if they want a date range for search

    # Filter rows
    shown_rows = []

    for transaction in account_rows:

        transaction_type = transaction["type"]
        # Filters for type of transaction using in for transaction_type if user inputs other close variations of transaction type
        if (chosen_type == "All" or chosen_type in transaction_type) and start_date <= transaction["date"] <= end_date:
            shown_rows.append(transaction)

    # Printing of rows and showing of 10 most recent transactions

    if len(shown_rows) == 0:
        print("No transactions found.")
        return

    #shows the last 10 transactions
    recent_rows = shown_rows[-statement_row_limit:]

    screen_lines = build_statements(account_number, account["holder_name"],
                                    recent_rows, len(shown_rows))
    for line in screen_lines:
        print(line)

    # Ask user if they want to export this transaction list?
    if acct.ask_yes_no("Export last 10 transactions to a text file? (y/n): "):
        file_lines = screen_lines

        export_statement(account_number, file_lines)


# Prepares statements requested by account user for exporting
def build_statements(account_number, holder_name, rows, total_rows):
    lines = []
    lines.append(f"--- Statement: {account_number} ({holder_name}) - Showing {len(rows)} of {total_rows} ---")
    lines.append(f"{'Date':<12}{'Type':<12}{'Amount':>14}{'Balance After':>16}")
    lines.append("-" * table_width)
    for transaction in rows:
        lines.append(
            f"{transaction['date']:<12}{transaction['type']:<12}{transaction['amount']:>14,.2f}{transaction['balance_after']:>16,.2f}")
    lines.append("-" * table_width)
    return lines


# Creation of file for statement
def export_statement(account_number, lines):
    file_name = f"statements_{account_number}.txt"
    try:
        with open(file_name, "w", encoding="utf-8") as file:
            for line in lines:
                file.write(line + "\n")
    except OSError:
        print_error("Could not save the statement file")
        return
    print_success(f"Statement exported to {file_name}")


# Checks if date inputted by user is correct
def ask_date(prompt):
    while True:
        text = input(prompt).strip()
        try:
            parsed = date.fromisoformat(text)
            return str(parsed)
        except ValueError:
            print_error("Invalid date. Use YYYY-MM-DD, like 2026-11-27")


# If user wants to sort by date
def ask_date_range():
    filter_range = acct.ask_yes_no("Filter by Date Range? (y/n): ")

    if filter_range == False:
        start_date = no_start_date
        end_date = no_end_date
        return start_date, end_date

    while True:
        start_date = ask_date("Select Start date (YYYY-MM-DD): ")
        end_date = ask_date("Select End date (YYYY-MM-DD): ")

        if start_date <= end_date:
            return start_date, end_date

        print_error("Start date must not be after end date")


def monthly_interests_post():
    eligible_count = 0
    total_interest = 0.0

    for number, account in acct.all_accounts.items():
        if is_interest_eligible(account["acc_type"], account["status"]) == False:
            continue
        interest = calculate_monthly_interest(account["balance"], account["interest_rate"])
        account["balance"] = round(interest + account["balance"], 2)
        history.record_transaction(number, "Interest", interest, account["balance"], "Monthly Interest")

        eligible_count = eligible_count + 1
        total_interest = total_interest + interest

    if eligible_count == 0:
        print("No eligible accounts for interest posting.")
        return

    print_success(f"Interest posted to {eligible_count} eligible Savings/Time Deposit accounts.")
    print(f"Total interest posted this cycle: PHP {total_interest:,.2f}")


# Check if account isn't checking nor frozen/closed
def is_interest_eligible(acc_type, status):
    if acc_type == "Savings" or acc_type == "TimeDeposit":
        if status == "Active":
            return True
    return False


# Calculates monthly interests using the formula for calculating interest: balance*rate_percent/100/12
def calculate_monthly_interest(balance, rate_percent):
    monthly_interest = round(balance * rate_percent / 100 / 12, 2)

    return monthly_interest
