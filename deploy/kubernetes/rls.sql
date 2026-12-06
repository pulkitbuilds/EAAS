-- PostgreSQL Row-Level Security (RLS) Tenant Isolation Policies
ALTER TABLE evaluation_runs ENABLE ROW LEVEL SECURITY;
ALTER TABLE evaluation_results ENABLE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation_runs ON evaluation_runs
    USING (organization_id = current_setting('app.current_tenant_id', true)::uuid);

CREATE POLICY tenant_isolation_results ON evaluation_results
    USING (organization_id = current_setting('app.current_tenant_id', true)::uuid);
