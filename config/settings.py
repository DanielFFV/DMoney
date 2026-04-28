from pathlib import Path

BASE_DIR = Path(__file__).parent.parent
DB_PATH = BASE_DIR / "dmoney.db"
APP_NAME = "DMoney"
VERSION = "1.0.0"
CURRENCY = "COP"
CURRENCY_SYMBOL = "$"

INCOME_CATEGORIES = [
    "Sueldo", "Obsequios", "Liquidación", "Documentos",
    "Entregas", "Retiro inversión", "Otro"
]

EXPENSE_CATEGORIES = [
    "Trabajo", "Carro", "Corte", "Teléfono", "Internet",
    "Energía", "Gym", "Mascota", "Aseo", "Mercado",
    "Ocasionales", "Otros", "Inversión", "Tarjeta de crédito",
    "Crédito", "Celular", "Streaming", "Salud"
]

INTEREST_TYPES = ["EA", "MV", "Diario", "Nominal"]

INVESTMENT_PLATFORMS = [
    "Lulo Bank", "NU Bank", "Trii", "Ualá",
    "Fondo de inversión", "CDT", "Acciones", "Otro"
]

DEBT_TYPES = ["Tarjeta de crédito", "Crédito libre inversión", "Hipoteca", "Vehículo", "Otro"]
