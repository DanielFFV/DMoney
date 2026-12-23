"""Initial schema

Revision ID: 0001
Revises: 
Create Date: 2025-01-15 10:30:00.000000

"""
import sqlalchemy as sa
from alembic import op

revision = '0001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Users table
    op.create_table(
        'users',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('email', sa.String(255), nullable=False),
        sa.Column('hashed_password', sa.String(255), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint('id', name='pk_users'),
    )
    op.create_index('ix_users_email', 'users', ['email'], unique=True)
    
    # Refresh tokens table
    op.create_table(
        'refresh_tokens',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('token_hash', sa.String(255), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE', name='fk_refresh_tokens_users'),
        sa.PrimaryKeyConstraint('id', name='pk_refresh_tokens'),
    )
    op.create_index('ix_refresh_tokens_token_hash', 'refresh_tokens', ['token_hash'], unique=True)
    op.create_index('ix_refresh_tokens_user_expires', 'refresh_tokens', ['user_id', 'expires_at'])
    
    # Categories table
    op.create_table(
        'categories',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=True),
        sa.Column('nombre', sa.String(100), nullable=False),
        sa.Column('color', sa.String(7), nullable=False, server_default='#6366f1'),
        sa.Column('icon', sa.String(50), nullable=True),
        sa.Column('es_sistema', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE', name='fk_categories_users'),
        sa.PrimaryKeyConstraint('id', name='pk_categories'),
    )
    op.create_index('ix_categories_user_nombre', 'categories', ['user_id', 'nombre'], unique=True)
    
    # Annual parameters table
    op.create_table(
        'annual_parameters',
        sa.Column('year', sa.Integer(), nullable=False),
        sa.Column('smlmv', sa.BigInteger(), nullable=False),
        sa.Column('auxilio_transporte', sa.BigInteger(), nullable=False),
        sa.Column('uvt_value', sa.BigInteger(), nullable=False),
        sa.Column('valid_from', sa.DateTime(timezone=True), nullable=False),
        sa.Column('valid_to', sa.DateTime(timezone=True), nullable=False),
        sa.Column('source_url', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint('year', name='pk_annual_parameters'),
    )
    op.create_index('ix_annual_parameters_valid_from', 'annual_parameters', ['valid_from'])
    op.create_check_constraint(
        'ck_annual_parameters_valid_range',
        'annual_parameters',
        'valid_from <= valid_to'
    )
    
    # Transactions table
    op.create_table(
        'transactions',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('gmail_message_id', sa.String(255), nullable=False),
        sa.Column('content_hash', sa.String(64), nullable=False),
        sa.Column('comercio', sa.String(200), nullable=False),
        sa.Column('monto_cop', sa.BigInteger(), nullable=False),
        sa.Column('fecha_hora', sa.DateTime(timezone=True), nullable=False),
        sa.Column('cuotas', sa.Integer(), nullable=True),
        sa.Column('categoria_id', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE', name='fk_transactions_users'),
        sa.ForeignKeyConstraint(['categoria_id'], ['categories.id'], ondelete='SET NULL', name='fk_transactions_categories'),
        sa.PrimaryKeyConstraint('id', name='pk_transactions'),
    )
    op.create_index('ix_transactions_user_id', 'transactions', ['user_id'])
    op.create_index('ix_transactions_gmail_message_id', 'transactions', ['gmail_message_id'], unique=True)
    op.create_index('ix_transactions_content_hash', 'transactions', ['content_hash'], unique=True)
    op.create_index('ix_transactions_user_fecha', 'transactions', ['user_id', 'fecha_hora'])
    op.create_index('ix_transactions_user_categoria', 'transactions', ['user_id', 'categoria_id'])
    op.create_check_constraint('ck_transactions_monto_positive', 'transactions', 'monto_cop > 0')
    
    # Email ingestion log table
    op.create_table(
        'email_ingestion_log',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('gmail_message_id', sa.String(255), nullable=False),
        sa.Column('content_hash', sa.String(64), nullable=False),
        sa.Column('stage', sa.String(50), nullable=False),
        sa.Column('result', sa.String(20), nullable=False),
        sa.Column('reason', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint('id', name='pk_email_ingestion_log'),
    )
    op.create_index('ix_email_ingestion_log_message_id', 'email_ingestion_log', ['gmail_message_id'])
    op.create_index('ix_email_ingestion_log_content_hash', 'email_ingestion_log', ['content_hash'])


def downgrade() -> None:
    op.drop_table('email_ingestion_log')
    op.drop_table('transactions')
    op.drop_table('annual_parameters')
    op.drop_table('categories')
    op.drop_table('refresh_tokens')
    op.drop_table('users')