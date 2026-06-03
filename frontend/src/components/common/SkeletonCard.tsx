import { cn } from "@/lib/utils";

interface SkeletonProps {
  className?: string;
}

export function Skeleton({ className }: SkeletonProps) {
  return (
    <div
      className={cn(
        "animate-pulse rounded-md bg-muted",
        className
      )}
    />
  );
}

export function ScoreCardSkeleton() {
  return (
    <div className="bg-card border border-border rounded-xl p-5">
      <div className="flex items-start justify-between mb-4">
        <Skeleton className="w-10 h-10 rounded-lg" />
        <Skeleton className="w-14 h-5 rounded-full" />
      </div>
      <Skeleton className="w-20 h-3 mb-2" />
      <Skeleton className="w-24 h-8 mb-1" />
      <Skeleton className="w-full h-1.5 mt-4 rounded-full" />
    </div>
  );
}

export function ChartSkeleton({ height = 300 }: { height?: number }) {
  return (
    <div className="bg-card border border-border rounded-xl p-5">
      <Skeleton className="w-32 h-4 mb-4" />
      <Skeleton className="w-full rounded-lg" style={{ height }} />
    </div>
  );
}

export function InsightSkeleton() {
  return (
    <div className="bg-card border border-border rounded-xl p-5">
      <div className="flex gap-3 mb-3">
        <Skeleton className="w-9 h-9 rounded-lg shrink-0" />
        <div className="flex-1">
          <Skeleton className="w-40 h-4 mb-2" />
          <Skeleton className="w-20 h-3" />
        </div>
      </div>
      <Skeleton className="w-full h-3 mb-2" />
      <Skeleton className="w-4/5 h-3 mb-2" />
      <Skeleton className="w-3/5 h-3" />
    </div>
  );
}
