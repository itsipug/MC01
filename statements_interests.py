from ui_helpers import print_main_menu_statements, print_divider, print_error
import account_management as acct
import transaction_history as history


def statements_interests():
   while True:
        print_main_menu_statements()
        print_divider()

        choice = input("Enter your choice: ").strip()

        match choice:
            case "1":
                view_statements()
            case "2":
                print("Run monthly interests posting selected")
            case "3":
                break
            case _:
                print("Invalid Choice")


#Todo: I think this code can be cleaned up with more helper functions
def view_statements():

    #Check if there's a created account
    if len(acct.all_accounts) == 0:
        print_error("Account not found")
        return


    account_number = input("Enter account number: ").strip().upper()

    #Does account number given match active account?
    if account_number not in acct.all_accounts:
        print_error("Account not found")
        return

    #Retrieve account information
    account = acct.all_accounts[account_number]

    #Retrieve transactions belonging to this account
    account_rows = history.get_account_transactions(account_number)

    #Transaction type filter
    valid_types = ("Deposit", "Withdrawal", "Transfer", "All")


    while True:
        chosen_type = input("Filter by type (Deposit/Withdrawal/Transfer/All): ").strip().title()
        if chosen_type in valid_types: #Checks if type inputted by user matches with valid types
            break
        print_error("Invalid Type")

    #Filter rows
    shown_rows = []

    for transaction in account_rows:

        transaction_type = transaction["type"]

        if chosen_type == "All" or chosen_type in transaction_type:
            shown_rows.append(transaction)


    #Printing of rows and showing of 10 most recent transactions
    recent_rows = shown_rows[-10:]
    if len(shown_rows) == 0:
        print("No transactions found.")
        return
    print(f"--- Statement: {account_number} ({account['holder_name']}) - Showing {len(recent_rows)} of {len(shown_rows)} ---")
    print(f"{'Date':<12}{'Type':<12}{'Amount':>14}{'Balance After':>16}")  # once, above the loop
    print("-"*54)
    for transaction in recent_rows:
        print(f"{transaction['date']:<12}{transaction['type']:<12}{transaction['amount']:>14,.2f}{transaction['balance_after']:>16,.2f}")


def monthly_interests_post():
    while True:
        pass