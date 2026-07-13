"""Initial schema: assets, prices, portfolios, portfolio_positions.

Revision ID: 0001_initial
Revises:
Create Date: 2026-07-13
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001_initial"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ASSET_CLASSES = ("equity", "etf", "commodity", "crypto", "fx", "index")


def upgrade() -> None:
    asset_class = sa.Enum(*ASSET_CLASSES, name="asset_class")

    op.create_table(
        "assets",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("ticker", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("asset_class", asset_class, nullable=False),
        sa.Column("currency", sa.String(length=8), nullable=False, server_default="USD"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.UniqueConstraint("ticker", name="uq_assets_ticker"),
    )
    op.create_index("ix_assets_ticker", "assets", ["ticker"])

    op.create_table(
        "prices",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("asset_id", sa.Integer(), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("close", sa.Numeric(20, 8), nullable=False),
        sa.Column("adj_close", sa.Numeric(20, 8), nullable=False),
        sa.ForeignKeyConstraint(["asset_id"], ["assets.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("asset_id", "date", name="uq_price_asset_date"),
    )
    op.create_index("ix_prices_asset_id", "prices", ["asset_id"])
    op.create_index("ix_prices_date", "prices", ["date"])

    op.create_table(
        "portfolios",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )

    op.create_table(
        "portfolio_positions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("portfolio_id", sa.Integer(), nullable=False),
        sa.Column("asset_id", sa.Integer(), nullable=False),
        sa.Column("usd_amount", sa.Float(), nullable=False),
        sa.ForeignKeyConstraint(["portfolio_id"], ["portfolios.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["asset_id"], ["assets.id"]),
    )
    op.create_index("ix_portfolio_positions_portfolio_id", "portfolio_positions", ["portfolio_id"])


def downgrade() -> None:
    op.drop_table("portfolio_positions")
    op.drop_table("portfolios")
    op.drop_index("ix_prices_date", table_name="prices")
    op.drop_index("ix_prices_asset_id", table_name="prices")
    op.drop_table("prices")
    op.drop_index("ix_assets_ticker", table_name="assets")
    op.drop_table("assets")
    sa.Enum(name="asset_class").drop(op.get_bind(), checkfirst=True)
