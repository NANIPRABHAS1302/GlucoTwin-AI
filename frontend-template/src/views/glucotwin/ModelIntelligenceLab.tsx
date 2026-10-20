import { useState } from "react";
import { Brain, ChevronDown, ChevronUp } from "lucide-react";
import { Card } from "@/components/ui/card";
import {
  PRODUCTION_FORECAST_METRICS,
  GROUPED_CV_METRICS,
  D1NAMO_EVALUATION,
  ABLATION_STUDY,
} from "@/data/glucoResearchData";
import {
  ResponsiveContainer,
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  Radar,
  Tooltip,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Legend,
} from "recharts";

// ─── Metric table ─────────────────────────────────────────────────────────────
interface TableColumn {
  label: string;
  field: string;
  fmt?: (v: unknown) => string;
  align?: string;
}

function MetricTable({
  title,
  subtitle,
  columns,
  rows,
}: {
  title: string;
  subtitle: string;
  columns: TableColumn[];
  rows: Record<string, unknown>[];
}) {
  return (
    <Card className="p-5 border border-border">
      <div className="mb-4">
        <h3 className="text-sm font-semibold text-foreground">{title}</h3>
        <p className="text-xs text-muted-foreground mt-0.5">{subtitle}</p>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-xs">
          <thead>
            <tr className="border-b border-border text-muted-foreground">
              {columns.map((c) => (
                <th
                  key={c.field}
                  className={`py-2 pr-4 font-medium ${c.align === "right" ? "text-right" : "text-left"}`}
                >
                  {c.label}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row, i) => (
              <tr key={i} className="border-b border-border/50 hover:bg-muted/30 transition-colors">
                {columns.map((c) => (
                  <td
                    key={c.field}
                    className={`py-2 pr-4 ${c.align === "right" ? "text-right tabular-nums" : ""} text-foreground`}
                  >
                    {c.fmt ? c.fmt(row[c.field]) : String(row[c.field] ?? "")}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  );
}

// ─── Ablation chart ───────────────────────────────────────────────────────────
function AblationChart({ horizon }: { horizon: 60 | 120 }) {
  const data = ABLATION_STUDY.filter((r) => r.horizonMinutes === horizon).map((r) => ({
    name: r.featureSet.replace(" (Primary Production)", "*"),
    "Model MAE": parseFloat(r.modelMAE.toFixed(2)),
    "Baseline MAE": parseFloat(r.baselineMAE.toFixed(2)),
  }));

  return (
    <Card className="p-5 border border-border">
      <div className="mb-4">
        <h3 className="text-sm font-semibold text-foreground">
          Ablation Study — {horizon}-minute Horizon
        </h3>
        <p className="text-xs text-muted-foreground mt-0.5">
          Feature-set impact on MAE · Shanghai T2DM held-out test set · * = production model
        </p>
      </div>
      <ResponsiveContainer width="100%" height={200}>
        <BarChart data={data} layout="vertical" barCategoryGap="25%">
          <CartesianGrid
            strokeDasharray="3 3"
            stroke="currentColor"
            strokeOpacity={0.07}
            horizontal={false}
          />
          <XAxis type="number" tick={{ fontSize: 10 }} unit=" mg" />
          <YAxis dataKey="name" type="category" width={190} tick={{ fontSize: 10 }} />
          <Tooltip
            formatter={(v: unknown) => [`${Number(v).toFixed(2)} mg/dL`]}
            contentStyle={{ borderRadius: 8, fontSize: 11 }}
          />
          <Legend wrapperStyle={{ fontSize: 11 }} />
          <Bar
            dataKey="Baseline MAE"
            fill="hsl(var(--muted-foreground))"
            fillOpacity={0.35}
            radius={[0, 4, 4, 0]}
          />
          <Bar dataKey="Model MAE" fill="hsl(var(--primary))" radius={[0, 4, 4, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </Card>
  );
}

// ─── Limitations ─────────────────────────────────────────────────────────────
function LimitationsSection() {
  const [open, setOpen] = useState(false);
  const items = [
    "Shanghai T2DM covers one hospital's T2DM outpatient/inpatient population. Generalizability to other ethnicities, care settings, or CGM brands is unknown.",
    "D1NAMO benchmark uses only 9 T1DM participants — cross-cohort results are indicative, not statistically definitive.",
    "Features are limited to 8 consecutive 15-min CGM lags plus recent mean, std, and trend. Meal logs, insulin, and activity data were not available for the production cohort.",
    "Models were trained on retrospective data only. Real-time sensor drift, calibration shifts, and malfunctions are not modeled.",
    "All metrics (MAE, RMSE) are aggregate averages across patients and windows. Per-patient variance can be substantially higher.",
    "No prospective clinical validation has been conducted. This system is a research prototype, not a medical device.",
  ];
  return (
    <Card className="p-5 border border-amber-500/30 bg-amber-500/5">
      <button
        onClick={() => setOpen((v) => !v)}
        className="flex w-full items-center justify-between text-sm font-semibold text-amber-800 dark:text-amber-400"
      >
        <span>Known Limitations and Caveats</span>
        {open ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
      </button>
      {open && (
        <ul className="mt-3 list-disc list-inside text-xs text-amber-800 dark:text-amber-400 flex flex-col gap-1.5">
          {items.map((item, i) => (
            <li key={i}>{item}</li>
          ))}
        </ul>
      )}
    </Card>
  );
}

// ─── Radar chart ─────────────────────────────────────────────────────────────
function RadarSummaryChart() {
  const data = [
    { metric: "60m MAE Impr.", value: PRODUCTION_FORECAST_METRICS[0].maeImprovementPct },
    { metric: "120m MAE Impr.", value: PRODUCTION_FORECAST_METRICS[1].maeImprovementPct },
    { metric: "D1NAMO 60m", value: ((33.37 - 29.52) / 33.37) * 100 },
    { metric: "D1NAMO 120m", value: ((51.80 - 46.94) / 51.80) * 100 },
    {
      metric: "CV CI Width",
      value:
        100 -
        Math.abs(
          GROUPED_CV_METRICS[0].maeCI95[1] - GROUPED_CV_METRICS[0].maeCI95[0]
        ) *
          20,
    },
  ];
  return (
    <Card className="p-5 border border-border">
      <div className="mb-4">
        <h3 className="text-sm font-semibold text-foreground">Model Performance Radar</h3>
        <p className="text-xs text-muted-foreground mt-0.5">
          Relative improvement (%) over persistence baseline across key evaluation dimensions
        </p>
      </div>
      <ResponsiveContainer width="100%" height={240}>
        <RadarChart data={data}>
          <PolarGrid stroke="currentColor" strokeOpacity={0.1} />
          <PolarAngleAxis dataKey="metric" tick={{ fontSize: 10 }} />
          <PolarRadiusAxis angle={90} domain={[0, 16]} tick={{ fontSize: 9 }} />
          <Radar
            name="% Improvement"
            dataKey="value"
            stroke="hsl(var(--primary))"
            fill="hsl(var(--primary))"
            fillOpacity={0.2}
          />
          <Tooltip
            formatter={(v: unknown) => [`${Number(v).toFixed(1)}%`]}
            contentStyle={{ borderRadius: 8, fontSize: 11 }}
          />
        </RadarChart>
      </ResponsiveContainer>
    </Card>
  );
}

// ─── Page ─────────────────────────────────────────────────────────────────────
export default function ModelIntelligenceLab() {
  return (
    <div className="flex flex-col gap-6 pb-8">
      <div className="flex flex-col gap-1">
        <div className="flex items-center gap-2">
          <Brain className="h-6 w-6 text-primary" />
          <h1 className="text-2xl font-bold tracking-tight text-foreground">
            Model Intelligence Lab
          </h1>
        </div>
        <p className="text-sm text-muted-foreground">
          Verified LightGBM evaluation metrics, cross-validation results, external benchmark, and
          ablation study. All values sourced from{" "}
          <code className="text-xs bg-muted px-1 rounded">reports/</code> artifacts.
        </p>
      </div>

      {/* Radar + D1NAMO */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <RadarSummaryChart />
        <MetricTable
          title="D1NAMO External Benchmark (Zero-Shot Generalization)"
          subtitle="9 T1DM participants · no fine-tuning · cross-cohort blind evaluation"
          columns={[
            { label: "Horizon", field: "horizonMinutes", fmt: (v) => `${v} min` },
            { label: "Participants", field: "participants", align: "right" },
            {
              label: "Windows",
              field: "windows",
              fmt: (v) => Number(v).toLocaleString(),
              align: "right",
            },
            {
              label: "Model MAE",
              field: "modelMAE",
              fmt: (v) => `${Number(v).toFixed(2)} mg/dL`,
              align: "right",
            },
            {
              label: "Pers. MAE",
              field: "persistenceMAE",
              fmt: (v) => `${Number(v).toFixed(2)} mg/dL`,
              align: "right",
            },
            {
              label: "MAE Diff",
              field: "maeDifference",
              fmt: (v) => `${Number(v).toFixed(2)} mg/dL`,
              align: "right",
            },
          ]}
          rows={D1NAMO_EVALUATION as unknown as Record<string, unknown>[]}
        />
      </div>

      {/* Ablation */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <AblationChart horizon={60} />
        <AblationChart horizon={120} />
      </div>

      {/* Production metrics */}
      <MetricTable
        title="Held-Out Test Set — Final Production Metrics"
        subtitle="Shanghai T2DM · 80/20 patient-grouped split · 20 test patients"
        columns={[
          { label: "Horizon", field: "horizonMinutes", fmt: (v) => `${v} min` },
          {
            label: "Pers. MAE",
            field: "persistenceMAE",
            fmt: (v) => `${Number(v).toFixed(2)}`,
            align: "right",
          },
          {
            label: "Model MAE",
            field: "modelMAE",
            fmt: (v) => `${Number(v).toFixed(2)}`,
            align: "right",
          },
          {
            label: "MAE Impr. %",
            field: "maeImprovementPct",
            fmt: (v) => `${Number(v).toFixed(2)}%`,
            align: "right",
          },
          {
            label: "Pers. RMSE",
            field: "persistenceRMSE",
            fmt: (v) => `${Number(v).toFixed(2)}`,
            align: "right",
          },
          {
            label: "Model RMSE",
            field: "modelRMSE",
            fmt: (v) => `${Number(v).toFixed(2)}`,
            align: "right",
          },
          {
            label: "RMSE Impr. %",
            field: "rmseImprovementPct",
            fmt: (v) => `${Number(v).toFixed(2)}%`,
            align: "right",
          },
        ]}
        rows={PRODUCTION_FORECAST_METRICS as unknown as Record<string, unknown>[]}
      />

      {/* Limitations */}
      <LimitationsSection />
    </div>
  );
}
