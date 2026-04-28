# DMoney 💰
**Gestión financiera personal — Python CLI profesional**

## Características

- Registro de ingresos por categoría (sueldo, extras, retiros)
- Seguimiento de gastos mensuales con desglose por categoría
- Gestión de deudas y tarjetas de crédito con plan de amortización automático
- Seguimiento de inversiones (Lulo Bank, NU Bank, Trii, Ualá) con cálculos de tasa EA/MV/Diaria
- Resumen financiero mensual con puntaje de salud financiera
- Importador directo desde tu Excel `Contabilidad_2025.xlsx`

## Instalación

```bash
# 1. Clonar o descomprimir el proyecto
cd dmoney

# 2. Crear entorno virtual (recomendado)
python -m venv .venv
source .venv/bin/activate        # macOS/Linux
.venv\Scripts\activate           # Windows

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Ejecutar
python main.py
```

## Estructura del proyecto

```
dmoney/
├── main.py                    # Punto de entrada (menú principal)
├── requirements.txt
├── config/
│   └── settings.py            # Categorías, plataformas, configuración
├── core/
│   ├── database.py            # SQLite — conexión y esquema
│   └── exceptions.py          # Excepciones de dominio
├── models/                    # (Extensión futura: ORM o dataclasses)
├── modules/
│   ├── income_manager.py      # CRUD de ingresos
│   ├── expense_manager.py     # CRUD de gastos
│   ├── debt_manager.py        # Deudas, TC, plan de pagos
│   ├── investment_manager.py  # Inversiones y bolsillos
│   └── summary_engine.py      # Estado financiero consolidado
├── ui/
│   ├── dashboard.py           # Tablas y paneles Rich
│   └── formatters.py          # Formato COP, porcentajes, colores
└── utils/
    ├── financial_calc.py      # Cálculos: EA→MV, interés compuesto
    ├── validators.py          # Validación de montos y tasas
    └── excel_importer.py      # Migración desde tu xlsx actual
```

## Importar tu Excel actual

Al ejecutar la opción `6. Importar desde Excel`, el sistema leerá automáticamente:

- **Hoja Ingresos** → tabla `incomes`
- **Hoja Gastos** → tabla `expenses`
- **Hoja Deudas** → tabla `debts` + planes de pago en `payment_plans`
- **Hoja Inversiones** → tabla `investments`

## Módulos futuros (arquitectura escalable)

| Módulo | Descripción |
|--------|-------------|
| `modules/budget_planner.py` | Presupuesto mensual por categoría |
| `modules/goal_tracker.py` | Metas de ahorro con proyección |
| `modules/tax_calculator.py` | Cálculo de retención en la fuente |
| `utils/reports.py` | Exportación a Excel/PDF |
| `ui/web_dashboard.py` | Dashboard web con FastAPI + Jinja2 |

## Fórmulas financieras implementadas

```python
# Conversión EA → MV
mv = (1 + ea) ** (1/12) - 1

# Interés compuesto
vf = capital * (1 + tasa) ** periodos

# Años para duplicar
años = log(2) / log(1 + ea)
```

## Base de datos

SQLite local (`dmoney.db`). Sin servidor, sin configuración. El archivo viaja contigo.
