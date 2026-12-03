from ui_helpers import print_header, PURPLE, RESET, print_error, BOLD

#Maximum amount of attempts for a user to login
max_attempts = 3
staff_credentials = {
    "teller": {"name": "Adrian Serrano", "password": "admin123", "role": "TELLER"},
    "manager": {"name": "John Doe", "password": "321admin", "role": "MANAGER"}
}


def login():

    """
    Show the login screen and allow up to max_attempts tries.
    Returns the matching staff record (dict) on success,
    or None if the user is locked out.
    """

    print_header("SecureBank - Staff Login")

    for attempt in range(1, max_attempts+1 ):
        # .strip() for avoiding trailing spaces leading to failed login
        username = input("Enter Username: ").strip()
        password = input("Enter Password: ")

        staff = staff_credentials.get(username)
        if staff is not None and staff["password"] == password:
            print("Login Successful!")
            print(f"{PURPLE}{BOLD}Welcome, {staff['name']} - Role: {staff['role']}{RESET}")
            return staff

        print_error(f"Incorrect Username or Password. Attempt {attempt} of {max_attempts}")

    print_error("Too many failed attempts. Access will be locked for this session ")
    return None

def is_branch_manager(staff):
    """Return True if this staff record has the BRANCH MANAGER role."""
    return staff["role"] == "MANAGER"

def requires_manager(staff):
    """Gatekeeper for manager-only actions.

    Returns True if allowed. Otherwise, prints a denial and returns False,
    so callers can just do: if not requires_manager(staff): return
    """
    if is_branch_manager(staff):
        return True
    print("ACCESS DENIED: This action requires Branch Manager privileges.")
    return False