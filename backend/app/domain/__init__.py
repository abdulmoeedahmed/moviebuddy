"""Domain model: plain Python classes that hold MovieBuddy's business rules.

They know nothing about HTTP or SQL. Services load rows from the database,
build these objects, and ask them questions (what does this seat cost? which
seats are free? does this show clash with another?).
"""
