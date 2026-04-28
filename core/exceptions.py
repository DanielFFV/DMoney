class DMoneyError(Exception):
    pass

class RecordNotFound(DMoneyError):
    pass

class InvalidAmount(DMoneyError):
    pass

class InvalidRate(DMoneyError):
    pass

class DatabaseError(DMoneyError):
    pass
