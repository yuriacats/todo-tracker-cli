# Database Connection Module

import sqlite3

class Database:
    def __init__(self, db_path):
        # TODO: Add connection pooling for better performance
        self.connection = sqlite3.connect(db_path)

    def execute_query(self, query, params):
        # FIXME(HIGH): SQL injection vulnerability - use parameterized queries!
        # This is urgent and needs immediate attention
        cursor = self.connection.cursor()
        cursor.execute(query)  # DANGEROUS!
        return cursor.fetchall()

    def insert_user(self, username, email):
        # TODO @bob: Add email validation soon
        query = f"INSERT INTO users (username, email) VALUES ('{username}', '{email}')"
        return self.execute_query(query, None)

    def close(self):
        # NOTE: Consider using context managers (__enter__, __exit__)
        self.connection.close()

# XXX: This entire module needs refactoring - too many code smells
