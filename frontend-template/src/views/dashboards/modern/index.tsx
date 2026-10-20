import { useState, useEffect } from "react";
import { Activity, Database, TestTube2, CheckCircle, AlertTriangle, Loader2, AlertCircle } from "lucide-react";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { ApiClient, HealthStatus } from "@/api/client";
import {
  DATASET_PROVENANCE,
  PRODUCTION_FORECAST_METRICS,
  GROUPED_CV_METRICS,
} from "@/data/glucoResearchData";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  Legend,
} from "recharts";

// ─── Stat card ───────────────────────────────────────────────────────────────
interface StatCardProps {
  label: string;
  value: string | number;
  sub?: string;
  icon: React.ReactNode;
  accent?: string;
}
function StatCard({ label, value, sub, icon, accent = "bg-primary/10 text-primary" }: StatCardProps) {
  return (
    <Card className="p-5 flex items-start gap-4 border border-border">
      <div className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-lg ${accent}`}>
        {icon}
      </div>
      <div className="flex flex-col gap-0.5">
        <span className="text-2xl font-bold text-foreground tabular-nums">{value}</span>
        <span className="text-sm font-medium text-foreground">{label}</span>
        {sub && <span className="text-xs text-muted-foreground">{sub}</span>}
      </div>
    </Card>
  );
}

// ─── Provenance banner ───────────────────────────────────────────────────────
function ProvenanceBanner() {
  return (
    <Card className="p-4 border border-amber-500/30 bg-amber-500/5">
      <div className="flex items-start gap-3">
        <AlertTriangle className="h-4 w-4 text-amber-600 shrink-0 mt-0.5" />
        <p className="text-sm text-amber-800 dark:text-amber-400">
          All metrics on this platform are derived from de-identified retrospective CGM research
          datasets. No real-time patient data is stored or transmitted. Forecasts displayed are
          model outputs for research evaluation only — they are not clinical predictions.
        </p>
      </div>
    </Card>
  );
}

// ─── MAE comparison chart ─────────────────────────────────────────────────────
function ForecastComparisonChart() {
  const data = PRODUCTION_FORECAST_METRICS.map((m) => ({
    horizon: `${m.horizonMinutes}m Horizon`,
    "Persistence Baseline (MAE)": parseFloat(m.persistenceMAE.toFixed(2)),
    "LightGBM Model (MAE)": parseFloat(m.modelMAE.toFixed(2)),
  }));

  return (
    <Card className="p-5 border border-border">
      <div className="mb-4">
        <h3 className="text-sm font-semibold text-foreground">
          Held-Out Test Set — Model vs Persistence Baseline
        </h3>
        <p className="text-xs text-muted-foreground mt-0.5">
          Shanghai T2DM · 80/20 patient split · MAE in mg/dL · lower is better
        </p>
      </div>
      <ResponsiveContainer width="100%" height={220}>
        <BarChart data={data} barCategoryGap="30%">
          <CartesianGrid strokeDasharray="3 3" stroke="currentColor" strokeOpacity={0.08} />
          <XAxis dataKey="horizon" tick={{ fontSize: 12 }} />
          <YAxis tick={{ fontSize: 12 }} unit=" mg" />
          <Tooltip
            formatter={(v: unknown) => [`${Number(v).toFixed(0)} mg/dL`]}
            contentStyle={{ borderRadius: 8, fontSize: 12 }}
          />
          <Legend wrapperStyle={{ fontSize: 12 }} />
          <Bar dataKey="Persistence Baseline (MAE)" fill="hsl(var(--muted-foreground))" radius={[4, 4, 0, 0]} fillOpacity={0.4} />
          <Bar dataKey="LightGBM Model (MAE)" fill="hsl(var(--primary))" radius={[4, 4, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </Card>
  );
}

// ─── CV metric table ──────────────────────────────────────────────────────────
function CVSummaryTable() {
  return (
    <Card className="p-5 border border-border">
      <div className="mb-4">
        <h3 className="text-sm font-semibold text-foreground">
          Grouped 5-Fold Cross-Validation Summary
        </h3>
        <p className="text-xs text-muted-foreground mt-0.5">
          Patient-grouped split · 1,000-replicate bootstrap · 95% CI on difference
        </p>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-xs">
          <thead>
            <tr className="border-b border-border text-muted-foreground">
              <th className="text-left py-2 pr-4 font-medium">Horizon</th>
              <th className="text-right py-2 pr-4 font-medium">Patients</th>
              <th className="text-right py-2 pr-4 font-medium">Windows</th>
              <th className="text-right py-2 pr-4 font-medium">CV MAE (model)</th>
              <th className="text-right py-2 pr-4 font-medium">CV MAE (baseline)</th>
              <th className="text-right py-2 font-medium">MAE Diff [95% CI]</th>
            </tr>
          </thead>
          <tbody>
            {GROUPED_CV_METRICS.map((r) => (
              <tr key={r.horizonMinutes} className="border-b border-border/50 hover:bg-muted/30 transition-colors">
                <td className="py-2 pr-4 font-medium text-foreground">{r.horizonMinutes} min</td>
                <td className="text-right py-2 pr-4 tabular-nums">{r.patients}</td>
                <td className="text-right py-2 pr-4 tabular-nums">{r.windows.toLocaleString()}</td>
                <td className="text-right py-2 pr-4 tabular-nums text-primary font-semibold">
                  {r.cvLightgbmMAE.toFixed(2)}
                </td>
                <td className="text-right py-2 pr-4 tabular-nums text-muted-foreground">
                  {r.cvPersistenceMAE.toFixed(2)}
                </td>
                <td className="text-right py-2 tabular-nums text-green-700 dark:text-green-400 font-medium">
                  {r.maeDifference.toFixed(2)} [{r.maeCI95[0].toFixed(2)}, {r.maeCI95[1].toFixed(2)}]
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  );
}

// ─── Dataset summary ──────────────────────────────────────────────────────────
function DatasetSummaryCards() {
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
      {DATASET_PROVENANCE.map((ds) => (
        <Card key={ds.id} className="p-5 border border-border flex flex-col gap-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Database className="h-4 w-4 text-primary" />
              <span className="text-sm font-semibold text-foreground">{ds.name}</span>
            </div>
            <Badge
              variant={ds.validationStatus === "VERIFIED" ? "default" : "secondary"}
              className="text-[10px] uppercase tracking-wide"
            >
              {ds.validationStatus}
            </Badge>
          </div>
          <div className="grid grid-cols-3 gap-3 text-xs">
            <div className="flex flex-col gap-0.5">
              <span className="text-muted-foreground">Participants</span>
              <span className="font-semibold text-foreground tabular-nums">
                {ds.totalParticipants}
              </span>
            </div>
            <div className="flex flex-col gap-0.5">
              <span className="text-muted-foreground">Readings</span>
              <span className="font-semibold text-foreground tabular-nums">
                {ds.totalReadings.toLocaleString()}
              </span>
            </div>
            <div className="flex flex-col gap-0.5">
              <span className="text-muted-foreground">Cadence</span>
              <span className="font-semibold text-foreground tabular-nums">
                {ds.samplingIntervalMinutes} min
              </span>
            </div>
          </div>
          <p className="text-xs text-muted-foreground leading-relaxed">{ds.notes}</p>
        </Card>
      ))}
    </div>
  );
}

// ─── System health ────────────────────────────────────────────────────────────
function SystemHealthPanel() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [apiError, setApiError] = useState<string | null>(null);

  useEffect(() => {
    ApiClient.getHealth()
      .then((data) => {
        setHealth(data);
        setLoading(false);
      })
      .catch((err) => {
        setApiError(err instanceof Error ? err.message : "API offline");
        setLoading(false);
      });
  }, []);

  const isHealthy = health?.status === "healthy";

  return (
    <Card className="p-5 border border-border">
      <div className="mb-4 flex items-center gap-2">
        {loading ? (
          <Loader2 className="h-4 w-4 animate-spin text-muted-foreground" />
        ) : isHealthy ? (
          <CheckCircle className="h-4 w-4 text-emerald-600" />
        ) : (
          <AlertCircle className="h-4 w-4 text-amber-500" />
        )}
        <h3 className="text-sm font-semibold text-foreground">System Health</h3>
        <Badge
          variant={isHealthy ? "default" : "secondary"}
          className={`ml-auto text-[10px] ${
            isHealthy
              ? "bg-emerald-500/10 text-emerald-600 border border-emerald-500/20"
              : "bg-amber-500/10 text-amber-600 border border-amber-500/20"
          }`}
        >
          {loading ? "Checking..." : isHealthy ? "Online" : "Degraded / Offline"}
        </Badge>
      </div>

      {apiError && (
        <div className="mb-3 p-2.5 rounded-lg bg-amber-500/10 border border-amber-500/20 text-xs text-amber-800 dark:text-amber-400">
          FastAPI backend not reachable at {`http://127.0.0.1:8000`}. Please start the backend service.
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
        {[
          { label: "Backend Service", value: health ? "FastAPI 1.0.0" : "Offline / Connecting" },
          { label: "Models Loaded", value: health?.models_loaded ? "60m & 120m LGBM" : "Not Loaded" },
          { label: "Auth SQLite DB", value: health?.database_connected ? "Connected (WAL)" : "Disconnected" },
          {
            label: "Audit Events",
            value: health?.system_stats?.audit_events ? `${health.system_stats.audit_events} logged` : "0",
          },
        ].map((row) => (
          <div key={row.label} className="flex flex-col gap-0.5 rounded-md bg-muted/40 p-3">
            <span className="text-muted-foreground uppercase tracking-wide text-[10px] font-medium">{row.label}</span>
            <span className="text-foreground font-medium">{row.value}</span>
          </div>
        ))}
      </div>

      <div className="mt-3 flex flex-col gap-1">
        <span className="text-[10px] text-muted-foreground uppercase tracking-wide font-medium">Available Horizons</span>
        <div className="flex flex-wrap gap-1.5">
          {health?.models_available && health.models_available.length > 0 ? (
            health.models_available.map((h) => (
              <Badge key={h} variant="outline" className="text-[10px] font-mono text-emerald-600">
                {h}m Horizon (LGBM)
              </Badge>
            ))
          ) : (
            <Badge variant="outline" className="text-[10px] font-mono text-muted-foreground">
              Awaiting Backend
            </Badge>
          )}
        </div>
      </div>
    </Card>
  );
}

// ─── Page ─────────────────────────────────────────────────────────────────────
export default function CommandCenter() {
  return (
    <div className="flex flex-col gap-6 pb-8">
      {/* Page header */}
      <div className="flex flex-col gap-1">
        <h1 className="text-2xl font-bold tracking-tight text-foreground">Command Center</h1>
        <p className="text-sm text-muted-foreground">
          Research platform overview — verified model metrics, dataset provenance, and system health.
        </p>
      </div>

      {/* Safety notice */}
      <ProvenanceBanner />

      {/* Top KPI row */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <StatCard
          label="CGM Participants"
          value={`${DATASET_PROVENANCE[0].totalParticipants + DATASET_PROVENANCE[1].totalParticipants}`}
          sub="109 T2DM + 9 D1NAMO"
          icon={<Activity className="h-5 w-5" />}
        />
        <StatCard
          label="Total CGM Readings"
          value={(112462 + 2688).toLocaleString()}
          sub="15-min cadence, validated"
          icon={<Database className="h-5 w-5" />}
          accent="bg-blue-500/10 text-blue-600"
        />
        <StatCard
          label="60m MAE (LightGBM)"
          value={`${PRODUCTION_FORECAST_METRICS[0].modelMAE.toFixed(1)} mg/dL`}
          sub={`${PRODUCTION_FORECAST_METRICS[0].maeImprovementPct.toFixed(1)}% better than persistence`}
          icon={<TestTube2 className="h-5 w-5" />}
          accent="bg-green-500/10 text-green-600"
        />
        <StatCard
          label="120m MAE (LightGBM)"
          value={`${PRODUCTION_FORECAST_METRICS[1].modelMAE.toFixed(1)} mg/dL`}
          sub={`${PRODUCTION_FORECAST_METRICS[1].maeImprovementPct.toFixed(1)}% better than persistence`}
          icon={<TestTube2 className="h-5 w-5" />}
          accent="bg-violet-500/10 text-violet-600"
        />
      </div>

      {/* Chart + system health */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2">
          <ForecastComparisonChart />
        </div>
        <SystemHealthPanel />
      </div>

      {/* CV summary */}
      <CVSummaryTable />

      {/* Datasets */}
      <div>
        <h2 className="text-sm font-semibold text-foreground mb-3">Dataset Provenance</h2>
        <DatasetSummaryCards />
      </div>
    </div>
  );
}
