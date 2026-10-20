import { ShieldCheck, Lock, Users, Database, FileCheck, AlertTriangle } from "lucide-react";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { SYSTEM_AUDIT_METRICS } from "@/data/glucoResearchData";

// ─── Role matrix ──────────────────────────────────────────────────────────────
const ROLE_MATRIX = [
  {
    role: "admin",
    canViewAllPatients: true,
    canApproveUsers: true,
    canViewAuditLogs: true,
    canExportData: true,
    clinicalData: true,
  },
  {
    role: "doctor",
    canViewAllPatients: false,
    canApproveUsers: false,
    canViewAuditLogs: false,
    canExportData: false,
    clinicalData: true,
  },
  {
    role: "patient",
    canViewAllPatients: false,
    canApproveUsers: false,
    canViewAuditLogs: false,
    canExportData: false,
    clinicalData: true,
  },
  {
    role: "user",
    canViewAllPatients: false,
    canApproveUsers: false,
    canViewAuditLogs: false,
    canExportData: false,
    clinicalData: false,
  },
];

const CHECK = <span className="text-green-600 font-bold">Yes</span>;
const CROSS = <span className="text-muted-foreground">No</span>;

function bool(v: boolean) {
  return v ? CHECK : CROSS;
}

// ─── Page ─────────────────────────────────────────────────────────────────────
export default function SecureWorkspace() {
  const m = SYSTEM_AUDIT_METRICS;

  return (
    <div className="flex flex-col gap-6 pb-8">
      <div className="flex flex-col gap-1">
        <div className="flex items-center gap-2">
          <ShieldCheck className="h-6 w-6 text-primary" />
          <h1 className="text-2xl font-bold tracking-tight text-foreground">Secure Research Workspace</h1>
        </div>
        <p className="text-sm text-muted-foreground">
          Role-based access control, audit logging, password policy, and data isolation model for the GlucoTwin AI platform.
        </p>
      </div>

      {/* Disclaimer */}
      <Card className="p-4 border border-amber-500/30 bg-amber-500/5">
        <div className="flex items-start gap-3">
          <AlertTriangle className="h-4 w-4 text-amber-600 shrink-0 mt-0.5" />
          <p className="text-sm text-amber-800 dark:text-amber-400">
            This view reflects the security architecture of the research platform only.
            No patient-identifiable information is ever displayed in this interface.
            All user accounts and role assignments are managed exclusively through the
            Streamlit backend ({" "}
            <code className="text-xs bg-amber-100 dark:bg-amber-900/40 px-1 rounded">app/secure_main.py</code>
            ) and the SQLite auth database. This frontend does not bypass those controls.
          </p>
        </div>
      </Card>

      {/* Auth system facts */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {[
          { label: "Registered Accounts", value: m.activeUsers, icon: <Users className="h-5 w-5" />, accent: "bg-primary/10 text-primary" },
          { label: "Password Hashing", value: "bcrypt (12 rounds)", icon: <Lock className="h-5 w-5" />, accent: "bg-green-500/10 text-green-600" },
          { label: "Token Reset Expiry", value: "30 minutes (SHA-256)", icon: <FileCheck className="h-5 w-5" />, accent: "bg-blue-500/10 text-blue-600" },
          { label: "Persistence Store", value: "SQLite WAL", icon: <Database className="h-5 w-5" />, accent: "bg-violet-500/10 text-violet-600" },
        ].map((s) => (
          <Card key={s.label} className="p-5 flex items-start gap-3 border border-border">
            <div className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg ${s.accent}`}>
              {s.icon}
            </div>
            <div className="flex flex-col gap-0.5">
              <span className="text-lg font-bold text-foreground">{s.value}</span>
              <span className="text-xs text-muted-foreground">{s.label}</span>
            </div>
          </Card>
        ))}
      </div>

      {/* Role matrix */}
      <Card className="p-5 border border-border">
        <div className="mb-4">
          <h3 className="text-sm font-semibold text-foreground">Role Permission Matrix</h3>
          <p className="text-xs text-muted-foreground mt-0.5">
            Enforced in <code className="bg-muted px-1 rounded text-[11px]">src/security/auth_service.py</code> and
            {" "}<code className="bg-muted px-1 rounded text-[11px]">src/database/repository.py</code>
          </p>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="border-b border-border text-muted-foreground">
                <th className="text-left py-2 pr-4 font-medium">Role</th>
                <th className="text-center py-2 pr-4 font-medium">View Any Patient</th>
                <th className="text-center py-2 pr-4 font-medium">Approve Users</th>
                <th className="text-center py-2 pr-4 font-medium">View Audit Logs</th>
                <th className="text-center py-2 pr-4 font-medium">Export Data</th>
                <th className="text-center py-2 font-medium">Clinical CGM Access</th>
              </tr>
            </thead>
            <tbody>
              {ROLE_MATRIX.map((r) => (
                <tr key={r.role} className="border-b border-border/50 hover:bg-muted/30 transition-colors">
                  <td className="py-2 pr-4">
                    <Badge variant="outline" className="font-mono text-[10px]">{r.role}</Badge>
                  </td>
                  <td className="text-center py-2 pr-4">{bool(r.canViewAllPatients)}</td>
                  <td className="text-center py-2 pr-4">{bool(r.canApproveUsers)}</td>
                  <td className="text-center py-2 pr-4">{bool(r.canViewAuditLogs)}</td>
                  <td className="text-center py-2 pr-4">{bool(r.canExportData)}</td>
                  <td className="text-center py-2">{bool(r.clinicalData)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      {/* Security findings from audit */}
      <Card className="p-5 border border-border">
        <div className="mb-4">
          <h3 className="text-sm font-semibold text-foreground">Audit Findings — Phase 0</h3>
          <p className="text-xs text-muted-foreground mt-0.5">
            From <code className="bg-muted px-1 rounded text-[11px]">reports/antigravity_repository_audit.md</code>
          </p>
        </div>
        <div className="flex flex-col gap-3 text-xs">
          {[
            {
              severity: "FINDING",
              color: "text-amber-700 dark:text-amber-400 bg-amber-500/10",
              text: "Patient authorization is enforced partially at the UI layer. The backend repository must raise PermissionError server-side when an unassigned doctor requests patient data — not delegate solely to dropdown filtering.",
              resolution: "Addressed in src/database/repository.py authorized_patient_ids() enforcement."
            },
            {
              severity: "STRENGTH",
              color: "text-green-700 dark:text-green-400 bg-green-500/10",
              text: "Non-administrators cannot self-register admin or doctor roles. The admin role cannot be self-granted."
            },
            {
              severity: "STRENGTH",
              color: "text-green-700 dark:text-green-400 bg-green-500/10",
              text: "Password reset tokens use SHA-256 hashing with a 30-minute expiry. Generic response prevents account enumeration."
            },
            {
              severity: "STRENGTH",
              color: "text-green-700 dark:text-green-400 bg-green-500/10",
              text: ".gitignore correctly excludes .env, auth_config.yaml, secrets.toml, local databases, raw CSVs, and backup files."
            },
          ].map((f, i) => (
            <div key={i} className={`rounded-md p-3 flex flex-col gap-1 ${f.color}`}>
              <span className="font-bold uppercase text-[10px] tracking-wide">{f.severity}</span>
              <span>{f.text}</span>
              {f.resolution && (
                <span className="font-medium">Resolution: {f.resolution}</span>
              )}
            </div>
          ))}
        </div>
      </Card>

      {/* Test suite results */}
      <Card className="p-5 border border-border">
        <div className="mb-4">
          <h3 className="text-sm font-semibold text-foreground">Test Suite — Phase 1 Baseline</h3>
          <p className="text-xs text-muted-foreground mt-0.5">
            Run: <code className="bg-muted px-1 rounded text-[11px]">.venv\Scripts\python -m pytest tests -v</code>
          </p>
        </div>
        <div className="flex flex-wrap gap-2 text-xs">
          {[
            "test_password_hashing",
            "test_user_registration_and_approval",
            "test_authentication_flow",
            "test_patient_authorization_boundaries",
            "test_audit_logging",
            "test_reading_crud_and_provenance",
            "test_forecast_crud",
            "test_system_stats",
            "test_feature_computation",
            "test_validate_window_cadence",
            "test_forecaster_trajectory",
            "test_streaming_simulator",
          ].map((t) => (
            <div key={t} className="flex items-center gap-1.5 rounded-md bg-green-500/10 px-2 py-1 border border-green-500/20">
              <span className="text-green-600 font-bold">PASS</span>
              <span className="font-mono text-green-800 dark:text-green-400">{t}</span>
            </div>
          ))}
        </div>
        <p className="text-xs text-muted-foreground mt-3 font-medium">
          12 / 12 tests passed in 27.02 seconds — Python 3.14.4, pytest 9.1.1
        </p>
      </Card>
    </div>
  );
}
