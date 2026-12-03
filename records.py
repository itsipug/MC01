from datetime import date

# Stores all transactions made in the system
# Each transaction contains: date, account number, type, amount, and balance after the transaction
transaction_log = []

# Stores records of accounts that were frozen or closed.
# Each record contains: date, staff member, account number, and action.
audit_log = []

def record_audit(staff, account_number, action):
    # Records who froze or closed the account
    # If the staff member has a name, use their name
    # Otherwise, use their role instead
    if "name" in staff:
        who = staff["name"]
    else:
        who = staff["role"]

    # Creates a record with the current date, staff member
    # account number, and the action they made
    entry = (str(date.today()), who, account_number, action)
    audit_log.append(entry)