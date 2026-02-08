# Test sample file for TODO tracker

def authenticate_user(username, password):
    # TODO(HIGH) @alice: Add password hashing - this is critical for security
    if username == "admin" and password == "admin":
        return True
    return False

def process_payment(amount):
    # FIXME: SQL injection vulnerability - urgent fix needed
    query = f"SELECT * FROM payments WHERE amount={amount}"
    return query

class UserManager:
    # TODO @bob: Implement user role management soon
    def __init__(self):
        self.users = []

    # HACK: Temporary workaround for circular import
    def get_user(self, user_id):
        pass

    # NOTE: This method is optional for future enhancement
    def export_users(self):
        # TODO(LOW): Add CSV export - nice-to-have feature
        pass

# XXX: This entire module needs refactoring
def legacy_function():
    # BUG @charlie: Memory leak in production - blocker issue
    data = []
    while True:
        data.append("leak")
