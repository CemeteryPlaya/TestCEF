"""initial schema

Revision ID: ea5ae89ad653
Revises: 
Create Date: 2026-07-22 01:40:51.651529

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'ea5ae89ad653'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'idempotency_keys',
        sa.Column('key', sa.String(length=255), nullable=False),
        sa.Column('request_fingerprint', sa.String(length=64), nullable=False),
        sa.Column('status_code', sa.Integer(), nullable=False),
        sa.Column('response_body', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('key'),
    )
    op.create_table(
        'wallets',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('balance', sa.Numeric(precision=20, scale=2), server_default='0', nullable=False),
        sa.Column('label', sa.String(length=255), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.CheckConstraint('balance >= 0', name='balance_non_negative'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_table(
        'operations',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('wallet_id', sa.UUID(), nullable=False),
        sa.Column('type', sa.Enum('deposit', 'transfer_in', 'transfer_out', name='operation_type'), nullable=False),
        sa.Column('amount', sa.Numeric(precision=20, scale=2), nullable=False),
        sa.Column('related_wallet_id', sa.UUID(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['related_wallet_id'], ['wallets.id']),
        sa.ForeignKeyConstraint(['wallet_id'], ['wallets.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_operations_wallet_id'), 'operations', ['wallet_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_operations_wallet_id'), table_name='operations')
    op.drop_table('operations')
    op.drop_table('wallets')
    op.drop_table('idempotency_keys')
    op.execute('DROP TYPE operation_type')
