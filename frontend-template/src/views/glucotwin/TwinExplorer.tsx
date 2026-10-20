import { useState, useEffect } from "react";
import { AlertTriangle, User, Activity, ChevronDown, ChevronUp } from "lucide-react";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { ApiClient } from "@/api/client";
import { useAuth } from "@/context/AuthContext";
import { DATASET_PROVENANCE, PATIENT_SAMPLE_PROFILES } from "@/data/glucoResearchData";
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  ReferenceLine,
} from "recharts";

// ─── Glucose range reference lines ───────────────────────────────────────────
const TIR_LOW = 70;
const TIR_HIGH = 180;

// ─── Mini sparkline card per patient ─────────────────────────────────────────
function PatientCard({
  record,
}: {
  record: (typeof PATIENT_SAMPLE_PROFILES)[0];
}) {
  const [expanded, setExpanded] = useState(false);
  const chartData = record.recentReadings.map((r) => ({
    time: r.timestamp.slice(11, 16),
    glucose: r.glucose,
    provenance: r.provenance,
  }));

  return (
    <Card className="p-5 border border-border flex flex-col gap-4">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-full bg-primary/10 border border-primary/20">
            <User className="h-4 w-4 text-primary" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-sm font-semibold text-foreground">
                Patient {record.patientId}
              </span>
              <Badge
                variant={record.status === "OK" ? "secondary" : "destructive"}
                className="text-[10px]"
              >
                {record.status}
              </Badge>
              <Badge variant="outline" className="text-[10px] font-mono">
                HISTORICAL
              </Badge>
            </div>
            <span className="text-xs text-muted-foreground">
              {record.firstTimestamp} — {record.lastTimestamp}
            </span>
          </div>
        </div>
        <button
          onClick={() => setExpanded((p) => !p)}
          className="text-muted-foreground hover:text-foreground transition-colors"
          aria-label="Toggle readings"
        >
          {expanded ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
        </button>
      </div>

      {/* Stats row */}
      <div className="grid grid-cols-4 gap-3 text-xs">
        {[
          { label: "Valid Readings", value: record.validCgmRows.toLocaleString() },
          { label: "Dropped", value: record.droppedRows },
          { label: "Gaps >22 min", value: record.gapsOver22Min },
          { label: "Cadence", value: `${record.medianIntervalMinutes} min` },
        ].map((s) => (
          <div key={s.label} className="flex flex-col gap-0.5">
            <span className="text-muted-foreground">{s.label}</span>
            <span className="font-semibold text-foreground tabular-nums">{s.value}</span>
          </div>
        ))}
      </div>

      {/* Sparkline */}
      <div>
        <div className="flex items-center gap-2 mb-2">
          <Activity className="h-3.5 w-3.5 text-muted-foreground" />
          <span className="text-[11px] text-muted-foreground">
            Last 8 CGM readings (retrospective, 15-min intervals) — source: de-identified research file
          </span>
        </div>
        <ResponsiveContainer width="100%" height={140}>
          <LineChart data={chartData}>
            <CartesianGrid strokeDasharray="3 3" stroke="currentColor" strokeOpacity={0.07} />
            <XAxis dataKey="time" tick={{ fontSize: 10 }} />
            <YAxis domain={[60, 220]} tick={{ fontSize: 10 }} unit=" mg" />
            <Tooltip
              formatter={(v: unknown) => [`${Number(v).toFixed(1)} mg/dL`, "Glucose"]}
              contentStyle={{ borderRadius: 8, fontSize: 11 }}
            />
            <ReferenceLine y={TIR_LOW} stroke="#ef4444" strokeDasharray="4 4" strokeOpacity={0.6} label={{ value: "70", fontSize: 9, fill: "#ef4444" }} />
            <ReferenceLine y={TIR_HIGH} stroke="#f59e0b" strokeDasharray="4 4" strokeOpacity={0.6} label={{ value: "180", fontSize: 9, fill: "#f59e0b" }} />
            <Line
              type="monotone"
              dataKey="glucose"
              stroke="hsl(var(--primary))"
              strokeWidth={2}
              dot={{ r: 3, fill: "hsl(var(--primary))" }}
              activeDot={{ r: 5 }}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>

      {/* Expanded readings table */}
      {expanded && (
        <div className="overflow-x-auto border border-border rounded-md">
          <table className="w-full text-xs">
            <thead className="bg-muted/40">
              <tr>
                <th className="text-left py-2 px-3 text-muted-foreground font-medium">Timestamp</th>
                <th className="text-right py-2 px-3 text-muted-foreground font-medium">Glucose (mg/dL)</th>
                <th className="text-right py-2 px-3 text-muted-foreground font-medium">Provenance</th>
              </tr>
            </thead>
            <tbody>
              {record.recentReadings.map((r, i) => (
                <tr key={i} className="border-t border-border/50 hover:bg-muted/30 transition-colors">
                  <td className="py-1.5 px-3 font-mono text-foreground">{r.timestamp}</td>
                  <td className="text-right py-1.5 px-3 tabular-nums text-foreground font-semibold">
                    {r.glucose.toFixed(1)}
                  </td>
                  <td className="text-right py-1.5 px-3">
                    <Badge variant="outline" className="text-[9px] font-mono">
                      {r.provenance}
                    </Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Card>
  );
}

// ─── Page ─────────────────────────────────────────────────────────────────────
export default function TwinExplorer() {
  const { user, isAuthenticated } = useAuth();
  const [authorizedPatientIds, setAuthorizedPatientIds] = useState<string[]>([]);

  useEffect(() => {
    if (isAuthenticated) {
      ApiClient.getAuthorizedPatients()
        .then((pids) => {
          setAuthorizedPatientIds(pids);
        })
        .catch(() => {
          setAuthorizedPatientIds([]);
        });
    } else {
      setAuthorizedPatientIds([]);
    }
  }, [isAuthenticated, user]);

  const displayedProfiles = isAuthenticated
    ? PATIENT_SAMPLE_PROFILES.filter((p) => authorizedPatientIds.includes(p.patientId))
    : PATIENT_SAMPLE_PROFILES;

  return (
    <div className="flex flex-col gap-6 pb-8">
      <div className="flex flex-col gap-1">
        <h1 className="text-2xl font-bold tracking-tight text-foreground">Digital Twin Explorer</h1>
        <p className="text-sm text-muted-foreground">
          CGM cohort profiles with verified data quality metrics. All records are de-identified retrospective research data.
        </p>
      </div>

      {/* Auth scope badge */}
      {isAuthenticated && (
        <Card className="p-3.5 border border-primary/20 bg-primary/5 flex items-center justify-between text-xs">
          <div className="flex items-center gap-2">
            <span className="h-2 w-2 rounded-full bg-emerald-500"></span>
            <span className="text-foreground font-medium">
              Authorized Scope for <strong className="font-semibold">{user?.username}</strong>:
            </span>
            <span className="text-muted-foreground font-mono">
              {authorizedPatientIds.length > 0
                ? `${authorizedPatientIds.length} patients accessible`
                : "No assigned patients"}
            </span>
          </div>
          <Badge variant="outline" className="text-[10px] uppercase font-mono">
            {user?.role}
          </Badge>
        </Card>
      )}

      {/* Data provenance notice */}
      <Card className="p-4 border border-amber-500/30 bg-amber-500/5">
        <div className="flex items-start gap-3">
          <AlertTriangle className="h-4 w-4 text-amber-600 shrink-0 mt-0.5" />
          <div className="text-sm text-amber-800 dark:text-amber-400 flex flex-col gap-1">
            <span className="font-medium">Retrospective Research Data</span>
            <span>
              CGM readings shown are de-identified historical observations from the Shanghai T2DM dataset.
              They are not real-time readings. Glucose ranges (70–180 mg/dL) are shown for context only.
              Reference lines are not clinical thresholds.
            </span>
          </div>
        </div>
      </Card>

      {/* Dataset source summary */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {DATASET_PROVENANCE.filter((d) => d.id === "shanghai-t2dm").map((ds) => (
          <Card key={ds.id} className="p-4 border border-border flex flex-col gap-2">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-foreground uppercase tracking-wide">Source Dataset</span>
              <Badge variant="secondary" className="text-[10px]">{ds.validationStatus}</Badge>
            </div>
            <span className="text-sm font-bold text-foreground">{ds.name}</span>
            <span className="text-xs text-muted-foreground">{ds.institution}</span>
            <span className="text-xs text-muted-foreground">Coverage: {ds.coveragePeriod}</span>
            <span className="text-xs text-muted-foreground">License: {ds.license}</span>
          </Card>
        ))}
        <Card className="p-4 border border-border flex flex-col gap-2">
          <span className="text-xs font-semibold text-foreground uppercase tracking-wide">
            Cohort Access
          </span>
          <span className="text-sm font-bold text-foreground">
            {isAuthenticated ? `${displayedProfiles.length} Profiles Displayed` : "3 of 109 Profiles (Sample)"}
          </span>
          <span className="text-xs text-muted-foreground">
            {isAuthenticated
              ? `Displaying verified cohort records matching your authenticated server-side role permissions (${user?.role}).`
              : "Sign in to filter views according to your clinical assignments and access limits."}
          </span>
          <span className="text-xs text-muted-foreground">
            Full cohort accessible via Python services and FastAPI endpoint.
          </span>
        </Card>
      </div>

      {/* Patient cards */}
      <div className="flex flex-col gap-4">
        {displayedProfiles.length > 0 ? (
          displayedProfiles.map((p) => (
            <PatientCard key={p.patientId} record={p} />
          ))
        ) : (
          <Card className="p-6 border border-border text-center text-sm text-muted-foreground">
            No patient profiles accessible with current role permissions.
          </Card>
        )}
      </div>
    </div>
  );
}
