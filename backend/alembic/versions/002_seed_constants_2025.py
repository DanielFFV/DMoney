"""seed constants 2025

Revision ID: 002_seed_constants_2025
Revises: 8236c902a4e1
Create Date: 2026-12-23

"""
from collections.abc import Sequence
from datetime import UTC, datetime

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = '002_seed_constants_2025'
down_revision: str | None = '8236c902a4e1'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


# Tabla de constantes anuales
annual_constants_table = sa.table(
    'annual_constants',
    sa.column('year', sa.Integer),
    sa.column('smmlv', sa.BigInteger),
    sa.column('aux_transporte', sa.BigInteger),
    sa.column('uvt', sa.BigInteger),
    sa.column('davibank_fee', sa.BigInteger),
    sa.column('davibank_insurance', sa.BigInteger),
    sa.column('davibank_mv_rate', sa.Numeric(10, 6)),
    sa.column('davibank_ea_rate', sa.Numeric(10, 6)),
    sa.column('valid_from', sa.DateTime(timezone=True)),
    sa.column('valid_to', sa.DateTime(timezone=True)),
    sa.column('source_url', sa.Text),
    sa.column('source_description', sa.Text),
)


def upgrade() -> None:
    """Inserta las constantes 2025 (valores oficiales Colombia)."""
    op.bulk_insert(
        annual_constants_table,
        [
            {
                'year': 2025,
                'smmlv': 1_423_500,           # SMLMV 2025
                'aux_transporte': 200_000,     # Auxilio transporte 2025
                'uvt': 49_799,                 # UVT 2025
                # Davibank fields: placeholder estimates - TODO: validate against >=3 real statements
                'davibank_fee': 15_000,        # Cuota manejo Davibank (estimado - TODO: validate)
                'davibank_insurance': 5_000,   # Seguro Davibank (estimado - TODO: validate)
                'davibank_mv_rate': 0.0193,    # Tasa MV Davibank (estimado - TODO: validate)
                'davibank_ea_rate': 0.2569,    # Tasa EA Davibank (estimado - TODO: validate)
                'valid_from': datetime(2025, 1, 1, tzinfo=UTC),
                'valid_to': datetime(2025, 12, 31, 23, 59, 59, tzinfo=UTC),
                'source_url': 'https://www.mincit.gov.co',
                'source_description': (
                    'Decreto 1625 de 2016 y resoluciones 2025 - '
                    'Valores oficiales SMLMV, UVT, auxilio transporte'
                ),
            },
        ],
    )


def downgrade() -> None:
    """Elimina las constantes 2025."""
    op.execute(
        "DELETE FROM annual_constants WHERE year = 2025"
    )