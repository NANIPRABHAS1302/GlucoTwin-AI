import React from "react";
import { Link } from "react-router";
import { Activity } from "lucide-react";

interface FullLogoProps {
  className?: string;
  collapsed?: boolean;
}

const FullLogo: React.FC<FullLogoProps> = ({ className = "", collapsed = false }) => {
  return (
    <Link to="/" className={`flex items-center gap-2.5 text-foreground no-underline ${className}`}>
      <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary text-primary-foreground shadow-sm">
        <Activity className="h-5 w-5 text-white" />
      </div>
      {!collapsed && (
        <div className="flex flex-col">
          <div className="flex items-center gap-1.5 font-bold tracking-tight text-base text-foreground">
            <span>GlucoTwin</span>
            <span className="text-primary text-xs uppercase font-extrabold px-1.5 py-0.5 rounded bg-primary/10 border border-primary/20">
              AI
            </span>
          </div>
          <span className="text-[10px] text-muted-foreground font-medium uppercase tracking-wider">
            Clinical Twin OS
          </span>
        </div>
      )}
    </Link>
  );
};

export default FullLogo;
