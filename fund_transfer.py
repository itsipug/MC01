import transaction_history as history #Save fund transfer transactions
import random
from datetime import date

import account_management as acct
from ui_helpers import print_main_menu_fund_transfer, print_divider,print_error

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

# every successful transfer is saved as a tuple, module 4 will read these later
# (date, account number, type, amount, balance after)



# ---------- module menu ----------
def fund_transfer():
    running = True
    while running:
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

    #Select and validate sender
    sender_number, sender = ask_valid_sender()

    if sender is None:
        return

    #Ask for receiver account number

    receiver_number = input("Enter receiving account number: ").strip().upper()

    if receiver_number == "":
        print_error("All receiving details are required.")
        return

    #Check if receiver exists
    if receiver_number not in acct.all_accounts:
        print_error("Receiving account not found.")
        return

    receiver = acct.all_accounts[receiver_number]

    #Prevent transfer from same account

    if sender_number == receiver_number:
        print_error("You can not transfer money to the same account")
        return

    #Check receiver status

    ok, message = check_status(sender["status"])

    if not ok:
        print_error("Receiver: " + message)
        return

    #Ask for transfer amount
    amount = ask_transfer_amount()

    if amount is None:
        return

    #Check sender's available balance
    floor = sender["min_balance"] - sender["overdraft_limit"]

    ok, message = check_funds(sender["balance"], floor,amount,0.0)

    if not ok:
        reject_transfer(message)
        return

    #Check daily limit of sender

    limit = daily_transfer_limits[sender["acc_type"]]

    already_sent = daily_transferred.get(sender_number, 0.0)

    ok, message = check_daily_limit(limit, already_sent, amount)

    if not ok:
        reject_transfer(message)
        return

    #Show transaction details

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


    #Ask for confirmation
    if acct.ask_yes_no("Confirm Internal transfer? (y/n): ") == False:
        print("Transfer Cancelled.")
        return

    if apply_internal_transfer(sender_number,sender,receiver_number,receiver,amount) == False:
        reject_transfer("Transfer failed unexpectedly.")
        return

    #TODO: Record transactions for both accounts
    reference = make_reference_number()

    print("\n✔ INTERNAL TRANSFER SUCCESSFUL!")
    print(f"Reference Number: {reference}")

    print_divider()
    print("UPDATED ACCOUNT BALANCES")
    print(f"Sender Balance:   PHP {sender['balance']:,.2f}")
    print(f"Receiver Balance: PHP {receiver['balance']:,.2f}")
    print_divider()

    history.record_transaction(sender_number,"Internal Transfer Out",amount,sender["balance"],f"To {receiver['holder_name']} ({receiver_number}) | Ref: {reference}")
    history.record_transaction(receiver_number,"Internal Transfer In",amount,receiver["balance"],f"From {sender['holder_name']} ({sender_number}) | Ref: {reference}")


def apply_internal_transfer(sender_number,sender, receiver_number, receiver, amount):
        #Old balances before transfer just in case something goes wrong
        old_sender_balance = sender["balance"]
        old_receiver_balance = receiver["balance"]
        old_daily = daily_transferred.get(sender_number,0.0)

        try:
            #Deduct from sender
            sender["balance"] = old_sender_balance - amount

            #Add to receiver
            receiver["balance"] = old_receiver_balance + amount

            daily_transferred[sender_number] = old_daily + amount

            return True

        except (TypeError, ValueError):
            #If something goes wrong restore old values
            sender["balance"] = old_sender_balance
            receiver["balance"] = old_receiver_balance

            daily_transferred[sender_number] = old_daily

            return False


def external_transfer():

    sender_number, sender = ask_valid_sender()

    if sender is None:
        return

    #Asks User for details
    bank_name = input("Enter receiving bank name: ").strip()
    receiver_number = input("Enter receiving account number: ").strip()
    receiver_name = input("Enter receiving account holder name: ").strip()

    if bank_name == "" or receiver_number == "" or receiver_name == "":
        print_error("All receiving details are required.")
        return

    amount = ask_transfer_amount()
    if amount is None:
        return

    # run every check BEFORE touching the balance
    # lowest allowed balance: savings = 500, checking = -5000, time deposit = 0
    floor = sender["min_balance"] - sender["overdraft_limit"]

    #Checl available funds including interbank fee
    ok, message = check_funds(sender["balance"], floor, amount, interbank_fee)

    if not ok:
        reject_transfer(message)
        return

#Check daily transfer limit for this account
    limit = daily_transfer_limits[sender["acc_type"]]

    already_sent = daily_transferred.get(sender_number, 0.0)

    ok, message = check_daily_limit(limit, already_sent, amount)

    if ok == False:
        reject_transfer(message)
        return

    # recipient verification step
    print_divider()
    print(f"Bank:    {bank_name}")
    print(f"Account: {receiver_number}")
    print(f"Name:    {receiver_name}")
    print(f"Amount:  PHP {amount:,.2f}")
    print(f"Fee:     PHP {interbank_fee:.2f}")
    print_divider()


    if acct.ask_yes_no("Confirm transfer? (y/n): ") == False:   # reusing y/n helper
        print("Transfer cancelled.")
        return

    if apply_external_transfer(sender_number, sender, amount, interbank_fee) == False:
        reject_transfer("Transfer failed unexpectedly.")
        return

    print(f"✔ Transfer successful. Reference number: {make_reference_number()}")
    print(f"New balance: PHP {sender['balance']:,.2f}")

    history.record_transaction(sender_number,"External Transfer",amount,sender["balance"],f"To {receiver_name} - {bank_name} ({receiver_number})"
    )


# ---------- helpers ----------

def reject_transfer(message):
    # used when a check fails before any money moved
    print_error(message)
    print("Transaction rolled back; no changes were made.")


def ask_transfer_amount():
    # returns the amount as a float, or None if the input was invalid
    text = input("Enter amount to transfer: ").strip()
    if acct.is_valid_amount(text) == False:        # reusing your validator from module 1
        print_error("Invalid amount. Enter a positive number.")
        return None
    return round(float(text), 2)


def make_reference_number():
    return f"IB{date.today():%Y%m%d}{random.randint(1000, 9999)}"


def ask_valid_sender():

    # Check if any accounts exist
    if len(acct.all_accounts) == 0:
        print_error("No account exists yet. Create one first.")
        return "", None

    # Reuse account_management's account lookup
    account_number = acct.find_account()

    if account_number == "":
        return "", None

    # Retrieve the selected account dictionary
    sender = acct.all_accounts[account_number]

    # Check account status
    ok, message = check_status(sender["status"])

    if not ok:
        print_error(message)
        return "", None



    if not ok:
        print_error("Receiver: " + message)
        return

    # Check time deposit maturity
    ok, message = check_time_deposit(
        sender["acc_type"],
        sender["maturity_date"]
    )

    if not ok:
        print_error(message)
        return "", None

    return account_number, sender


def apply_external_transfer(account_number, sender, amount, fee):
    # the only place that changes numbers. Two things change (balance + daily total),
    # so if the second one fails we undo the first. Returns True if it worked.
    old_balance = sender["balance"]
    old_daily = daily_transferred.get(account_number, 0.0)
    try:
        sender["balance"] = sender["balance"] - amount - fee
        daily_transferred[account_number] = old_daily + amount
        return True
    except TypeError:                      # e.g. a balance that isn't a number
        sender["balance"] = old_balance
        daily_transferred[account_number] = old_daily
        return False






# ---------- checks ----------
# these take plain values (not acct.something) so they never need to change
# when the account storage changes. Each returns (ok, error_message)

#Checks if account is active
def check_status(status):
    if status != "Active":
        return False, f"This account is {status}. Only Active accounts can transfer."
    return True, ""

#Checks if account is a timedeposit and if its transferring before maturity date
def check_time_deposit(acc_type, maturity_date):
    if acc_type == "TimeDeposit":
        if date.today() < date.fromisoformat(maturity_date):
            return False, "Cannot transfer from a Time Deposit account before maturity."
    return True, ""


#Checks if accounts will reach overdraft limit (hey wait isnt overdraft only for checking?)
#Checks if after transfer would leave the balance with negative
def check_funds(balance, floor, amount, fee):
    # floor = the lowest balance the account is allowed to reach
    if balance - amount - fee < floor:
        if floor < 0:
            limit_name = "overdraft limit"
        else:
            limit_name = "minimum balance"
        if fee > 0:
            return False, (f"Insufficient funds. Interbank transfer fee (PHP {fee:.2f}) "
                           f"would push this account below its {limit_name}.")
        return False, f"Insufficient funds. This would push the account below its {limit_name}."
    return True, ""


def check_daily_limit(limit, already_sent, amount):
    if already_sent + amount > limit:
        remaining = limit - already_sent
        return False, (f"Daily transfer limit of PHP {limit:,.2f} exceeded. "
                       f"Remaining today: PHP {remaining:,.2f}.")
    return True, ""


