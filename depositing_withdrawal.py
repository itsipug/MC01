from datetime import date
from ui_helpers import print_divider, print_main_menu_deposit_withdrawal, is_valid_amount, ask_yes_no, YELLOW,RESET,GREEN
import account_management as acct
from datetime import date                    # to compare today with the maturity date
import transaction_history as history     #To save deposit/withdrawals

# SecureBank - Module 2: Deposit & Withdrawal (Milestone 1)
# - deposit money
# - withdraw money with the rules for each account type

OVERDRAFT_FEE = 50.0
LARGE_TRANSACTION = 20000.0    # above this we need to confirm twice

# daily withdrawal limits per account type
# (brief doesn't give numbers so these are ours)
SAVINGS_DAILY_LIMIT = 50000.0
CHECKING_DAILY_LIMIT = 100000.0
TIME_DEPOSIT_DAILY_LIMIT = 200000.0

# running total for the session
withdrawn_today = {}

#  helper functions
def get_daily_limit(acc_type):
    if acc_type == "Savings":
        return SAVINGS_DAILY_LIMIT
    elif acc_type == "Checking":
        return CHECKING_DAILY_LIMIT
    else:
        return TIME_DEPOSIT_DAILY_LIMIT

def get_withdrawn_today(number):
    # adds up today's withdrawals from the transaction history
    # (overdraft fees are a different type so they don't count)
    today = str(date.today())
    total = 0.0
    for t in history.get_account_transactions(number):
        if t["type"] == "Withdrawal" and t["date"] == today:
            total = total + t["amount"]
    return total

def select_account():
    # asks for the account number and checks if we can use it
    # returns True if ok, False if we should stop
    number = acct.find_account()
    if number == "":
        return ""

    # is there an account?
    status = acct.all_accounts[number]["status"]
    if status == "Frozen":
        print("X ERROR: This account is FROZEN. No transactions allowed.")
        return ""
    if status == "Closed":
        print("X ERROR: This account is CLOSED. No transactions allowed.")
        return ""
    return number

def ask_amount(word):
    # word is just for the prompt ("deposit" or "withdrawal")
    # is_valid_amount is from module 1 so we don't write it again
    while True:
        text = input(f"Enter {word} amount: ").strip()
        if is_valid_amount(text):
            return float(text)
        print("X INVALID AMOUNT. Enter a positive number.")

def double_confirm(word, amount):
    # over 20,000 = confirm twice
    # returns True if ok to continue, False if cancelled
    if amount <= LARGE_TRANSACTION:
        return True        # small amount, skip

    print(f"{YELLOW}⚠ Large transaction detected (over PHP {LARGE_TRANSACTION:,.0f}). Please confirm twice.{RESET}")
    # 1st confirm
    if acct.ask_yes_no(f"Confirm {word} of PHP {amount:,.2f}? (y/n): ") == False:
        print("Transaction cancelled by staff.")
        return False
    # 2nd confirm
    if acct.ask_yes_no(f"{YELLOW}Confirm AGAIN to proceed? (y/n):  {RESET}") == False:
        print("Transaction cancelled by staff.")
        return False
    return True


# deposit
def deposit():
    number = select_account()
    if number == "":
        return

    account = acct.all_accounts[number]  # this account's dictionary
    amount = ask_amount("deposit")

    # confirm twice if it's big
    if double_confirm("deposit", amount) == False:
        return

    # add the money
    account["balance"] = account["balance"] + amount
    history.record_transaction(number, "Deposit", amount, account["balance"])
    print(f"{GREEN} ✔ Deposit processed. {RESET}")
    print(f"{GREEN} New balance: PHP {account['balance']:,.2f} {RESET}")

#  withdrawal
# order of the checks:
# account -> time deposit lock -> amount -> daily limit -> balance rules per type -> large confirm -> then change the balance
# balance only changes at the very end after everything passed
def withdraw():
    number = select_account()
    if number == "":
        return

    account = acct.all_accounts[number]

    # time deposit lock
    # dates are "YYYY-MM-DD" text so comparing them as text works
    # we check this before asking the amount since it's blocked no matter what
    if account["acc_type"] == "TimeDeposit":
        today = str(date.today())
        if today < account["maturity_date"]:
            print("X ERROR: This is a Time Deposit account. Withdrawals are locked")
            print(f"  until the maturity date ({account['maturity_date']}).")
            return

    amount = ask_amount("withdrawal")

    # daily limit (add the new amount to what was already withdrawn)
    daily_limit = get_daily_limit(account["acc_type"])
    if withdrawn_today[number] + amount > daily_limit:
        remaining = daily_limit - withdrawn_today[number]
        print(f"X ERROR: Daily withdrawal limit of PHP {daily_limit:,.2f} would be exceeded.")
        print(f"  Remaining allowance today: PHP {remaining:,.2f}")
        return

    # balance rules per account type
    # uses_overdraft remembers if we need to charge the 50 fee later
    uses_overdraft = False

    if account["acc_type"] == "Savings":
        # savings must keep the minimum balance (500)
        if account["balance"] - amount < account["min_balance"]:
            available = account["balance"] - account["min_balance"]
            print(f"Savings accounts must keep a minimum balance of PHP {account['min_balance']:,.2f}.")
            print(f"  Maximum you can withdraw now: PHP {available:,.2f}")
            return

    elif account["acc_type"] == "Checking":
        # checking can go below zero but only up to the overdraft limit
        if amount > account["balance"]:
            # the fee counts too so we subtract it when checking the limit
            balance_after = account["balance"] - amount - OVERDRAFT_FEE
            if balance_after < -account["overdraft_limit"]:
                print(f"ERROR: This withdrawal would go past the overdraft limit of PHP {account['overdraft_limit']:,.2f}.")
                return
            # warn first then ask
            print(f"Current balance: PHP {account['balance']:,.2f}")
            print("⚠ This withdrawal exceeds the available balance. Overdraft")
            print(f"  protection will apply a PHP {OVERDRAFT_FEE:.2f} fee.")
            if ask_yes_no("Proceed with overdraft withdrawal? (y/n): ") == False:
                print("Transaction cancelled by staff.")
                return
            uses_overdraft = True

    else:  # time deposit that already matured
        # no overdraft, can't go below zero
        if amount > account["balance"]:
            print(f"ERROR: Insufficient funds. Balance is PHP {account['balance']:,.2f}.")
            return

    # confirm twice if big
    if double_confirm("withdrawal", amount) == False:
        return

    # everything passed so now we change the balance
    account["balance"] = account["balance"] - amount
    history.record_transaction(number, "Withdrawal", amount, account["balance"])

    if uses_overdraft:
        account["balance"] = account["balance"] - OVERDRAFT_FEE
        history.record_transaction((number, "Overdraft Fee", OVERDRAFT_FEE, account["balance"]))
        print(f"{GREEN} ✔ Withdrawal processed with overdraft. {RESET}")
        print(f"{GREEN}New balance: PHP {account["balance"]:,.2f} (includes PHP {OVERDRAFT_FEE:.2f} overdraft fee){RESET}")
    else:
        print(f"{GREEN} ✔ Withdrawal processed. {RESET}")
        print(f"{GREEN} New balance: PHP {account["balance"]:,.2f} {RESET}")

    print(f"Withdrawn today: PHP {withdrawn_today[number]:,.2f} of PHP {daily_limit:,.2f} limit")

#  module menu
# main menu calls this: deposit_withdrawal()
def deposit_withdrawal():
    running = True
    while running:
        print_main_menu_deposit_withdrawal()
        print_divider()
        choice = input("Select an option: ").strip()

        if choice == "1":
            deposit()
        elif choice == "2":
            withdraw()
        elif choice == "3":
            running = False    # back to main menu
        else:
            print("X Invalid option. Please enter 1-3.")