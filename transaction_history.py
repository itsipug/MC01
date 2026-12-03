from datetime import date

transactions = []

#Records transactions and can be called by other functions with transactions
def record_transaction(account_number, transaction_type, amount, balance_after, description=""):

    transaction = {
        "date": str(date.today()),
        "account_number": account_number,
        "type": transaction_type,
        "amount": amount,
        "balance_after": balance_after,
        "description": description
    }

    transactions.append(transaction)

#Calling of account transactions for viewing especially for statements and other related modules
def get_account_transactions(account_number):

    account_transactions = []

    for transaction in transactions:
        if transaction["account_number"] == account_number:
            account_transactions.append(transaction)

    return account_transactions