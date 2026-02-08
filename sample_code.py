"""
Sample code with various TODO comments for testing
"""

def authenticate(username, password):
    # TODO(HIGH) @alice: Implement proper password hashing
    # Currently using plain text - SECURITY ISSUE
    if username == "admin" and password == "admin":
        return True
    return False


def process_data(data):
    # FIXME: SQL injection vulnerability - use parameterized queries
    query = f"SELECT * FROM users WHERE id = {data['id']}"
    return query


def calculate_total(items):
    # HACK: Temporary workaround for negative prices
    total = sum(item['price'] for item in items if item['price'] > 0)
    return total


def send_email(recipient, message):
    # TODO(MEDIUM) @bob: Add email validation
    # TODO: Implement retry logic for failed sends
    print(f"Sending email to {recipient}: {message}")


class UserManager:
    def __init__(self):
        # NOTE: Consider using a connection pool
        self.db = None

    def create_user(self, username):
        # BUG: Race condition when creating users
        # TODO(LOW): Add nice-to-have feature - user avatar support
        pass


# XXX: This entire module needs refactoring
def legacy_function():
    # FIXME(HIGH): Critical bug - data corruption possible
    pass
