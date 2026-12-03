
import transaction_history as history
import random
from datetime import date

import account_management as acct
from ui_helpers import (
    print_main_menu_fund_transfer,
    print_divider,
    print_error,
    print_success
)


interbank_fee = 25.0

# daily limits just made up our own limits per accounts
daily_transfer_limits = {
    "Savings": 50000.0,
    "Checking": 100000.0,
    "TimeDeposit": 50000.0,
}

# running total sent this session, keyed by account number
# keyed by number so it already works once there are many accounts
daily_transferred = {}


# ---------- module menu ----------

def fund_transfer():
    while True:
        print_main_menu_fund_transfer()
        print_divider()

        choice = input("Select an option: ").strip()

        match choice:
            case "1":
                internal_transfer()
            case "2":
                external_transfer()
            case "3":
                break
            case _:
                print_error("Invalid choice.")


# ---------- transfers ----------

def internal_transfer():
    # select and validate sender
    sender_number, sender = ask_valid_sender()

    if sender is None:
        return

    # ask for receiver account number
    receiver_number = input("Enter receiving account number: ").strip().upper()

    if not receiver_number:
        print_error("All receiving details are required.")
        return

    # check if receiver exists
    if receiver_number not in acct.all_accounts:
        print_error("Receiving account not found.")
        return

    receiver = acct.all_accounts[receiver_number]

    # prevent transfer from same account
    if sender_number == receiver_number:
        print_error("You cannot transfer money to the same account.")
        return

    # check receiver status
    ok, message = check_status(receiver["status"])

    if not ok:
        print_error("Receiver: " + message)
        return

    # ask for transfer amount
    amount = ask_transfer_amount()

    if amount is None:
        return

    # check sender's available balance
    floor = sender["min_balance"] - sender["overdraft_limit"]

    ok, message = check_funds(sender["balance"], floor, amount, 0.0)

    if not ok:
        reject_transfer(message)
        return

    # check daily transfer limit
    ok, message = check_transfer_limit(sender_number, sender, amount)

    if not ok:
        reject_transfer(message)
        return

    # show transaction details
    print_divider()
    print("INTERNAL TRANSFER DETAILS")
    print_divider()

    print(f"From Account: {sender_number}")
    print(f"Sender Name:  {sender['holder_name']}")
    print(f"To Account:   {receiver_number}")
    print(f"Receiver:     {receiver['holder_name']}")
    print(f"Amount:       PHP {amount:,.2f}")
    print("Transfer Fee: PHP 0.00")
    print(f"Total:        PHP {amount:,.2f}")

    print_divider()

    # ask for confirmation
    if not acct.ask_yes_no("Confirm Internal transfer? (y/n): "):
        print("Transfer cancelled.")
        return

    if not apply_internal_transfer(
        sender_number, sender, receiver_number, receiver, amount
    ):
        reject_transfer("Transfer failed unexpectedly.")
        return

    reference = make_reference_number()

    print_success("INTERNAL TRANSFER SUCCESSFUL!")
    print(f"Reference Number: {reference}")

    print_divider()
    print("UPDATED ACCOUNT BALANCES")
    print(f"Sender Balance:   PHP {sender['balance']:,.2f}")
    print(f"Receiver Balance: PHP {receiver['balance']:,.2f}")
    print_divider()

    history.record_transaction(
        sender_number,
        "Internal Transfer Out",
        amount,
        sender["balance"],
        f"To {receiver['holder_name']} ({receiver_number}) | Ref: {reference}"
    )

    history.record_transaction(
        receiver_number,
        "Internal Transfer In",
        amount,
        receiver["balance"],
        f"From {sender['holder_name']} ({sender_number}) | Ref: {reference}"
    )


def apply_internal_transfer(sender_number, sender, receiver_number, receiver, amount):
    # old balances before transfer in case something goes wrong
    old_sender_balance = sender["balance"]
    old_receiver_balance = receiver["balance"]
    old_daily = daily_transferred.get(sender_number, 0.0)

    try:
        # deduct from sender
        sender["balance"] = old_sender_balance - amount

        # add to receiver
        receiver["balance"] = old_receiver_balance + amount

        daily_transferred[sender_number] = old_daily + amount

        return True

    except (TypeError, ValueError):
        # restore old values if something goes wrong
        sender["balance"] = old_sender_balance
        receiver["balance"] = old_receiver_balance
        daily_transferred[sender_number] = old_daily

        return False


def external_transfer():
    sender_number, sender = ask_valid_sender()

    if sender is None:
        return

    # ask for receiving details
    bank_name = input("Enter receiving bank name: ").strip()
    receiver_number = input("Enter receiving account number: ").strip()
    receiver_name = input("Enter receiving account holder name: ").strip()

    if not bank_name or not receiver_number or not receiver_name:
        print_error("All receiving details are required.")
        return

    amount = ask_transfer_amount()

    if amount is None:
        return

    # check available funds including interbank fee
    floor = sender["min_balance"] - sender["overdraft_limit"]

    ok, message = check_funds(
        sender["balance"], floor, amount, interbank_fee
    )

    if not ok:
        reject_transfer(message)
        return

    # check daily transfer limit
    ok, message = check_transfer_limit(sender_number, sender, amount)

    if not ok:
        reject_transfer(message)
        return

    # show recipient details
    print_divider()
    print("EXTERNAL TRANSFER DETAILS")
    print_divider()

    print(f"Bank:    {bank_name}")
    print(f"Account: {receiver_number}")
    print(f"Name:    {receiver_name}")
    print(f"Amount:  PHP {amount:,.2f}")
    print(f"Fee:     PHP {interbank_fee:.2f}")
    print(f"Total:   PHP {amount + interbank_fee:,.2f}")

    print_divider()

    # ask for confirmation
    if not acct.ask_yes_no("Confirm transfer? (y/n): "):
        print("Transfer cancelled.")
        return

    if not apply_external_transfer(
        sender_number, sender, amount, interbank_fee
    ):
        reject_transfer("Transfer failed unexpectedly.")
        return

    reference = make_reference_number()

    print_success("EXTERNAL TRANSFER SUCCESSFUL!")
    print(f"Reference Number: {reference}")
    print_success(f"New balance: PHP {sender['balance']:,.2f}")

    history.record_transaction(
        sender_number,
        "External Transfer",
        amount,
        sender["balance"],
        f"To {receiver_name} - {bank_name} ({receiver_number}) | Ref: {reference}"
    )


# ---------- helpers ----------

def reject_transfer(message):
    # used when a check fails before any money moves
    print_error(message)
    print("Transaction rolled back; no changes were made.")


def ask_transfer_amount():
    # returns the amount as a float, or None if the input is invalid
    text = input("Enter amount to transfer: ").strip()

    if not acct.is_valid_amount(text):
        print_error("Invalid amount. Enter a positive number.")
        return None

    return round(float(text), 2)


def make_reference_number():
    return f"IB{date.today():%Y%m%d}{random.randint(1000, 9999)}"


def ask_valid_sender():
    # check if any accounts exist
    if not acct.all_accounts:
        print_error("No account exists yet. Create one first.")
        return "", None

    # reuse account_management's account lookup
    account_number = acct.find_account()

    if not account_number:
        return "", None

    # retrieve the selected account
    sender = acct.all_accounts[account_number]

    # check account status
    ok, message = check_status(sender["status"])

    if not ok:
        print_error(message)
        return "", None

    # check time deposit maturity
    ok, message = check_time_deposit(
        sender["acc_type"],
        sender["maturity_date"]
    )

    if not ok:
        print_error(message)
        return "", None

    return account_number, sender


def check_transfer_limit(account_number, sender, amount):
    # check daily transfer limit for this account
    limit = daily_transfer_limits[sender["acc_type"]]
    already_sent = daily_transferred.get(account_number, 0.0)

    return check_daily_limit(limit, already_sent, amount)


def apply_external_transfer(account_number, sender, amount, fee):
    # update balance and daily total, restoring old values if something fails
    old_balance = sender["balance"]
    old_daily = daily_transferred.get(account_number, 0.0)

    try:
        sender["balance"] = old_balance - amount - fee
        daily_transferred[account_number] = old_daily + amount

        return True

    except (TypeError, ValueError):
        sender["balance"] = old_balance
        daily_transferred[account_number] = old_daily

        return False


# ---------- checks ----------

# each check returns (ok, error_message)

# checks if account is active
def check_status(status):
    if status != "Active":
        return False, f"This account is {status}. Only Active accounts can transfer."

    return True, ""


# checks if a time deposit has reached its maturity date
def check_time_deposit(acc_type, maturity_date):
    if acc_type == "TimeDeposit":
        if date.today() < date.fromisoformat(maturity_date):
            return False, "Cannot transfer from a Time Deposit account before maturity."

    return True, ""


# checks if the transfer would exceed the available funds
def check_funds(balance, floor, amount, fee):
    # floor = the lowest balance the account is allowed to reach
    if balance - amount - fee < floor:
        limit_name = "overdraft limit" if floor < 0 else "minimum balance"

        if fee > 0:
            return False, (
                f"Insufficient funds. Interbank transfer fee (PHP {fee:.2f}) "
                f"would push this account below its {limit_name}."
            )

        return False, (
            f"Insufficient funds. This would push the account below its {limit_name}."
        )

    return True, ""


# checks if the transfer exceeds the daily limit
def check_daily_limit(limit, already_sent, amount):
    if already_sent + amount > limit:
        remaining = limit - already_sent

        return False, (
            f"Daily transfer limit of PHP {limit:,.2f} exceeded. "
            f"Remaining today: PHP {remaining:,.2f}."
        )

    return True, ""
