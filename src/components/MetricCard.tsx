import type { LucideIcon } from "lucide-react";
import { pnlClass } from "../lib/utils";

interface MetricCardProps {
  label: string;
  value: string;
  change?: string;
  changeValue?: number;
  icon?: LucideIcon;
  loading?: boolean;
}

export function MetricCard({
  label,
  value,
  change,
  changeValue,
  icon: Icon,
  loading,
}: MetricCardProps) {
  return (
    <div className="metric-card">
      <div className="metric-card-header">
        <span className="metric-label">{label}</span>
        {Icon && <Icon size={16} className="metric-icon" />}
      </div>
      {loading ? (
        <div className="metric-skeleton" />
      ) : (
        <>
          <div className="metric-value">{value}</div>
          {change && (
            <div
              className={`metric-change ${
                changeValue !== undefined ? pnlClass(changeValue) : ""
              }`}
            >
              {change}
            </div>
          )}
        </>
      )}
    </div>
  );
}
