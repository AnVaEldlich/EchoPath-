"""Privacy: the learner's copy of everything EchoPath keeps about them.

Each module exports its own rows (`export_for_user` in its service); this module only puts the
pieces together. Deleting the account lives in identity, which owns the user row.
"""
