import { motion } from "framer-motion";
import { TrendingUp, TrendingDown, Minus } from "lucide-react";
import { cn, scoreToColor, getScoreDiff } from "@/lib/utils";
import type { LucideIcon } from "lucide-react";

interface ScoreCardProps {
  title: string;
  score: number;
  prevScore?: number;
  icon: LucideIcon;
  description?: string;
  index?: number;
}

export default function ScoreCard({
  title,
  score,
  prevScore,
  icon: Icon,
  description,
  index = 0,
}: ScoreCardProps) {
  const color = scoreToColor(score);
  const diff = prevScore !== undefined ? getScoreDiff(score, prevScore) : null;

  return (
    <motion.div
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.05, duration: 0.4 }}
      className="bg-card border border-border rounded-xl p-5 hover:border-primary/40 transition-colors group"
    >
      <div className="flex items-start justify-between mb-4">
        <div
          className="w-10 h-10 rounded-lg flex items-center justify-center"
          style={{ backgroundColor: `${color}20` }}
        >
          <Icon className="w-5 h-5" style={{ color }} />
        </div>
        {diff && (
          <div
            className={cn(
              "flex items-center gap-1 text-xs font-medium px-2 py-1 rounded-full",
              diff.isPositive ? "bg-green-500/10 text-green-500" : "bg-red-500/10 text-red-500"
            )}
          >
            {diff.isPositive ? (
              <TrendingUp className="w-3 h-3" />
            ) : (
              <TrendingDown className="w-3 h-3" />
            )}
            {diff.value > 0 ? `${diff.isPositive ? "+" : "-"}${diff.value}` : <Minus className="w-3 h-3" />}
          </div>
        )}
      </div>

      <div className="space-y-1">
        <p className="text-xs text-muted-foreground font-medium uppercase tracking-wide">{title}</p>
        <div className="flex items-baseline gap-1">
          <span className="text-3xl font-bold" style={{ color }}>
            {Math.round(score)}
          </span>
          <span className="text-muted-foreground text-sm">/100</span>
        </div>
        {description && <p className="text-xs text-muted-foreground mt-1">{description}</p>}
      </div>

      {/* Score bar */}
      <div className="mt-4 h-1.5 bg-muted rounded-full overflow-hidden">
        <motion.div
          className="h-full rounded-full"
          style={{ backgroundColor: color }}
          initial={{ width: 0 }}
          animate={{ width: `${score}%` }}
          transition={{ duration: 1, ease: "easeOut", delay: index * 0.05 + 0.2 }}
        />
      </div>
    </motion.div>
  );
}
