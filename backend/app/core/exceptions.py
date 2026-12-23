"""
Excepciones de dominio.
"""

class DomainError(Exception):
    """Error de regla de negocio."""
    pass


class InsufficientFundsError(DomainError):
    pass


class InvalidTransactionError(DomainError):
    pass


class ValidationError(DomainError):
    pass