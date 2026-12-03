
from datetime import date

# each item: (date, account_number, type, amount, balance_after)
# type is "Deposit", "Withdrawal", "Overdraft Fee", "Interest", ...
transaction_log = []

# each item: (date, who, account_number, action)
# action is "Freeze" or "Close"
audit_log = []


def record_transaction(account_number, trans_type, amount, balance_after):
    # adds one line to the transaction history
    entry = (str(date.today()), account_number, trans_type, amount, balance_after)
    transaction_log.append(entry)


def record_audit(staff, account_number, action):
    # adds one line to the audit trail (who froze/closed which account)
    # use the staff name if the login gave one, if not use the role
    if "name" in staff:
        who = staff["name"]
    else:
        who = staff["role"]
    entry = (str(date.today()), who, account_number, action)
    audit_log.append(entry)