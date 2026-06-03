import { motion } from "framer-motion";
import { Sparkles, TrendingUp, AlertTriangle, CheckCircle2, ChevronRight } from "lucide-react";
import { formatRelativeTime } from "@/lib/utils";
import type { InsightResponse } from "@/types";
import { Badge } from "@/components/ui/badge";

interface InsightCardProps {
  insight: InsightResponse;
  compact?: boolean;
}

export default function InsightCard({ insight, compact = false }: InsightCardProps) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      className="bg-gradient-to-br from-brand-500/10 to-purple-600/10 border border-brand-500/20 rounded-xl p-5"
    >
      <div className="flex items-start gap-3 mb-3">
        <div className="w-9 h-9 rounded-lg bg-brand-500/20 flex items-center justify-center shrink-0">
          <Sparkles className="w-4 h-4 text-brand-500" />
        </div>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1">
            <h3 className="font-semibold text-sm truncate">{insight.title}</h3>
            <Badge variant="secondary" className="text-xs shrink-0">
              {insight.period}
            </Badge>
          </div>
          <p className="text-xs text-muted-foreground">{formatRelativeTime(insight.created_at)}</p>
        </div>
      </div>

      <p className="text-sm text-muted-foreground leading-relaxed mb-4 line-clamp-3">
        {insight.summary}
      </p>

      {!compact && (
        <>
          {insight.highlights && insight.highlights.length > 0 && (
            <div className="space-y-1.5 mb-3">
              {insight.highlights.slice(0, 3).map((h, i) => (
                <div key={i} className="flex items-start gap-2">
                  <CheckCircle2 className="w-3.5 h-3.5 text-green-500 mt-0.5 shrink-0" />
                  <span className="text-xs text-muted-foreground">{h}</span>
                </div>
              ))}
            </div>
          )}

          {insight.warnings && insight.warnings.length > 0 && (
            <div className="space-y-1.5 mb-3">
              {insight.warnings.slice(0, 2).map((w, i) => (
                <div key={i} className="flex items-start gap-2">
                  <AlertTriangle className="w-3.5 h-3.5 text-amber-500 mt-0.5 shrink-0" />
                  <span className="text-xs text-muted-foreground">{w}</span>
                </div>
              ))}
            </div>
          )}

          {insight.recommendations && insight.recommendations.length > 0 && (
            <div className="border-t border-border/50 pt-3 space-y-2">
              <p className="text-xs font-medium text-foreground">Recommendations</p>
              {insight.recommendations.slice(0, 3).map((r, i) => (
                <div key={i} className="flex items-start gap-2">
                  <ChevronRight className="w-3.5 h-3.5 text-brand-500 mt-0.5 shrink-0" />
                  <span className="text-xs text-muted-foreground">{r}</span>
                </div>
              ))}
            </div>
          )}
        </>
      )}
    </motion.div>
  );
}
