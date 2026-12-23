---
name: db-migrations
description: Reglas de Alembic: migraciones reversibles, nunca editar una aplicada, datos de prueba. Se activa al cambiar el esquema.
---
# Migraciones de Base de Datos - FinControl

## Herramienta: Alembic

```bash
# Inicializar (ya hecho en Sprint 0)
cd backend && alembic init infrastructure/migrations

# Crear migración nueva
cd backend && alembic revision --autogenerate -m "descripción_corta"

# Aplicar
cd backend && alembic upgrade head

# Revertir (testear siempre)
cd backend && alembic downgrade -1
```

## Reglas de oro

1. **Nunca editar una migración ya aplicada** (en cualquier entorno). Si hay error → nueva migración correctiva.
2. **Todas las migraciones deben ser reversibles** (`upgrade` + `downgrade` probados).
3. **`--autogenerate` solo como base** — revisar y ajustar siempre el script generado.
4. **Datos de prueba en migraciones separadas** (seeds), no en migraciones de esquema.
5. **Índices y constraints** con nombres explícitos (convención: `ix_<table>_<col>`, `fk_<table>_<ref_table>`, `uq_<table>_<cols>`, `ck_<table>_<cond>`).

## Estructura de migración

```python
# infrastructure/migrations/versions/xxxx_descripcion.py
"""descripción_corta

Revision ID: xxxx
Revises: yyyy
Create Date: 2025-01-15 10:30:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = 'xxxx'
down_revision = 'yyyy'
branch_labels = None
depends_on = None

def upgrade() -> None:
    # 1. Tablas nuevas
    op.create_table(
        'annual_parameters',
        sa.Column('year', sa.Integer(), nullable=False),
        sa.Column('smlmv', sa.Integer(), nullable=False),
        sa.Column('auxilio_transporte', sa.Integer(), nullable=False),
        sa.Column('uvt_value', sa.Integer(), nullable=False),
        sa.Column('valid_from', sa.Date(), nullable=False),
        sa.Column('valid_to', sa.Date(), nullable=False),
        sa.Column('source_url', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint('year', name='pk_annual_parameters'),
    )
    
    # 2. Índices
    op.create_index('ix_annual_parameters_valid_from', 'annual_parameters', ['valid_from'])
    
    # 3. Constraints con nombre
    op.create_check_constraint(
        'ck_annual_parameters_valid_range',
        'annual_parameters',
        'valid_from <= valid_to'
    )
    
    # 4. Datos semilla (solo si es tabla de catálogo/parámetros)
    op.bulk_insert(
        sa.table(
            'annual_parameters',
            sa.column('year', sa.Integer),
            sa.column('smlmv', sa.Integer),
            sa.column('auxilio_transporte', sa.Integer),
            sa.column('uvt_value', sa.Integer),
            sa.column('valid_from', sa.Date),
            sa.column('valid_to', sa.Date),
            sa.column('source_url', sa.Text),
        ),
        [
            {
                'year': 2025,
                'smlmv': 1_300_000,
                'auxilio_transporte': 162_000,
                'uvt_value': 47_065,
                'valid_from': '2025-01-01',
                'valid_to': '2025-12-31',
                'source_url': 'https://www.dian.gov.co/resolucion-000162-2024',
            }
        ]
    )

def downgrade() -> None:
    # Orden inverso exacto
    op.drop_constraint('ck_annual_parameters_valid_range', 'annual_parameters', type_='check')
    op.drop_index('ix_annual_parameters_valid_from', table_name='annual_parameters')
    op.drop_table('annual_parameters')
```

## Convenciones de naming

| Objeto | Patrón | Ejemplo |
|--------|--------|---------|
| Tabla | `snake_case`, plural | `transactions`, `annual_parameters` |
| PK | `pk_<table>` | `pk_transactions` |
| FK | `fk_<table>_<ref_table>` | `fk_transactions_users` |
| Índice | `ix_<table>_<col(s)>` | `ix_transactions_user_id` |
| Unique | `uq_<table>_<col(s)>` | `uq_transactions_gmail_message_id` |
| Check | `ck_<table>_<cond>` | `ck_transactions_amount_positive` |
| Secuencia | `<table>_<col>_seq` | `transactions_id_seq` |

## Tipos de datos para dinero

```python
# ENTEROS en COP (preferido)
sa.Column('amount_cop', sa.BigInteger(), nullable=False)  # Hasta 9 quintillones

# DECIMAL para tasas, factores
sa.Column('interest_rate', sa.Numeric(precision=10, scale=6), nullable=False)

# NUNCA: sa.Float(), sa.REAL(), sa.Numeric sin scale
```

## Migraciones de datos (backfill)

```python
def upgrade() -> None:
    # 1. Agregar columna nullable
    op.add_column('transactions', sa.Column('category_id', sa.Integer(), nullable=True))
    
    # 2. Backfill en lotes (para tablas grandes)
    connection = op.get_bind()
    connection.execute(sa.text("""
        UPDATE transactions
        SET category_id = (
            SELECT id FROM categories WHERE name = 'General'
        )
        WHERE category_id IS NULL
    """))
    
    # 3. Hacer NOT NULL + FK
    op.alter_column('transactions', 'category_id', nullable=False)
    op.create_foreign_key(
        'fk_transactions_categories', 'transactions', 'categories',
        ['category_id'], ['id'], ondelete='RESTRICT'
    )

def downgrade() -> None:
    op.drop_constraint('fk_transactions_categories', 'transactions', type_='foreignkey')
    op.drop_column('transactions', 'category_id')
```

## Test de migración (obligatorio en CI)

```python
# tests/test_migrations.py
import pytest
from alembic.config import Config
from alembic.script import ScriptDirectory
from alembic.migration import MigrationContext
from sqlalchemy import create_engine

def test_migrations_up_down():
    """Todas las migraciones suben y bajan sin error."""
    engine = create_engine("sqlite:///:memory:")
    config = Config("backend/alembic.ini")
    config.set_main_option("sqlalchemy.url", "sqlite:///:memory:")
    
    script = ScriptDirectory.from_config(config)
    revisions = list(script.walk_revisions("base", "heads"))
    
    with engine.connect() as conn:
        context = MigrationContext.configure(conn)
        
        for rev in reversed(revisions):  # De base a head
            # Upgrade
            script._upgrade_revs("head", rev.revision)
            # Verificar que se puede hacer downgrade
            script._downgrade_revs(rev.revision, "base")
```

## Checklist antes de commit

- [ ] `alembic upgrade head` funciona en DB limpia.
- [ ] `alembic downgrade -1` funciona y revierte exactamente.
- [ ] `alembic upgrade head` otra vez funciona (idempotente).
- [ ] Nombres de constraints/índices explícitos.
- [ ] Tipos de dinero correctos (`BigInteger` o `Numeric`).
- [ ] Sin `sa.Float()` ni `sa.REAL()`.
- [ ] Datos semilla solo en tablas de catálogo.
- [ ] Test de migración pasa.