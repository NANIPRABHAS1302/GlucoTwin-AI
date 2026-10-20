import { uniqueId } from "lodash";
import {
  Activity,
  FlaskConical,
  Brain,
  ShieldCheck,
  Atom,
  LucideIcon,
} from "lucide-react";

export interface ChildItem {
  id?: number | string;
  name: string;
  icon?: LucideIcon;
  items?: ChildItem[];
  item?: unknown;
  url?: string;
  color?: string;
  disabled?: boolean;
  subtitle?: string;
  badge?: boolean;
  badgeType?: string;
  badgeContent?: string;
  isActive?: boolean;
  external?: boolean;
  isPro?: boolean;
}

export interface MenuItem {
  heading?: string;
  name?: string;
  icon?: LucideIcon;
  id?: number;
  to?: string;
  item?: MenuItem[];
  items?: ChildItem[];
  url?: string;
  disabled?: boolean;
  subtitle?: string;
  badgeType?: string;
  badge?: boolean;
  badgeContent?: string;
  isActive?: boolean;
  isPro?: boolean;
}

const sidebaritems: MenuItem[] = [
  {
    heading: "Platform",
    items: [
      {
        id: uniqueId(),
        name: "Command Center",
        icon: Activity,
        url: "/",
        subtitle: "Research overview and system health",
      },
      {
        id: uniqueId(),
        name: "Digital Twin Explorer",
        icon: Atom,
        url: "/twin-explorer",
        subtitle: "CGM cohort data and patient profiles",
      },
    ],
  },
  {
    heading: "Research Tools",
    items: [
      {
        id: uniqueId(),
        name: "Simulation Laboratory",
        icon: FlaskConical,
        url: "/simulation-lab",
        subtitle: "Streaming CGM playback and forecasting",
      },
      {
        id: uniqueId(),
        name: "Model Intelligence Lab",
        icon: Brain,
        url: "/model-intelligence",
        subtitle: "Evaluation metrics and ablation analysis",
      },
    ],
  },
  {
    heading: "Security",
    items: [
      {
        id: uniqueId(),
        name: "Secure Research Workspace",
        icon: ShieldCheck,
        url: "/secure-workspace",
        subtitle: "Role-based access and audit logs",
      },
    ],
  },
];

export default sidebaritems;
