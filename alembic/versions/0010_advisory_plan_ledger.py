"""Add metadata-only advisory execution ledger with tenant/workspace RLS."""
from alembic import op
import sqlalchemy as sa

revision = '0010_advisory_plan_ledger'
down_revision = '0009_enterprise_scope'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('advisory_plan_executions',
        sa.Column('plan_id',sa.String(32),primary_key=True),
        sa.Column('tenant_id',sa.String(64),nullable=False),
        sa.Column('workspace_id',sa.String(64),nullable=False),
        sa.Column('actor',sa.String(128),nullable=False),
        sa.Column('fingerprint',sa.String(64),nullable=False),
        sa.Column('expires_at',sa.BigInteger(),nullable=False),
        sa.Column('status',sa.String(32),nullable=False),
        sa.Column('step_count',sa.Integer(),nullable=False),
        sa.Column('completed_count',sa.Integer(),nullable=False),
        sa.Column('created_at',sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()),
        sa.Column('updated_at',sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()))
    op.create_index('ix_advisory_plan_scope_actor','advisory_plan_executions',['tenant_id','workspace_id','actor'])
    if op.get_bind().dialect.name=='postgresql':
        predicate="tenant_id = NULLIF(current_setting('app.tenant_id', true), '') AND workspace_id = NULLIF(current_setting('app.workspace_id', true), '')"
        op.execute('ALTER TABLE advisory_plan_executions ENABLE ROW LEVEL SECURITY')
        op.execute('ALTER TABLE advisory_plan_executions FORCE ROW LEVEL SECURITY')
        op.execute(f'CREATE POLICY tenant_isolation_advisory_plan_executions ON advisory_plan_executions USING ({predicate}) WITH CHECK ({predicate})')
        if op.get_bind().execute(sa.text("SELECT 1 FROM pg_roles WHERE rolname='hsaai_app'")).scalar():
            op.execute('GRANT SELECT, INSERT, UPDATE ON advisory_plan_executions TO hsaai_app')
            op.execute('REVOKE DELETE ON advisory_plan_executions FROM hsaai_app')


def downgrade():
    raise RuntimeError('Preserve the one-use execution ledger; restore a verified backup instead')
