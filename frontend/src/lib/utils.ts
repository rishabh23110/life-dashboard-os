import { type ClassValue, clsx } from "clsx";
import { twMerge } from "tailwind-merge";
import { format, formatDistanceToNow } from "date-fns";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatScore(score: number): string {
  return Math.round(score).toString();
}

export function scoreLabel(score: number): string {
  if (score >= 85) return "Excellent";
  if (score >= 70) return "Good";
  if (score >= 50) return "Fair";
  if (score >= 30) return "Poor";
  return "Critical";
}

export function scoreBadgeVariant(score: number): "success" | "warning" | "destructive" | "secondary" {
  if (score >= 70) return "success";
  if (score >= 50) return "warning";
  if (score >= 30) return "destructive";
  return "secondary";
}

export function burnoutBadgeVariant(level: string): "success" | "warning" | "destructive" | "secondary" {
  const map: Record<string, "success" | "warning" | "destructive" | "secondary"> = {
    low: "success",
    moderate: "warning",
    high: "destructive",
    critical: "destructive",
  };
  return map[level] ?? "secondary";
}

export function formatCurrency(amount: number, currency = "USD"): string {
  return new Intl.NumberFormat("en-US", { style: "currency", currency }).format(amount);
}

export function formatDate(dateStr: string): string {
  return format(new Date(dateStr), "MMM d, yyyy");
}

export function formatRelativeTime(dateStr: string): string {
  return formatDistanceToNow(new Date(dateStr), { addSuffix: true });
}

export function getScoreDiff(current: number, previous: number): { value: number; isPositive: boolean } {
  const diff = current - previous;
  return { value: Math.abs(Math.round(diff * 10) / 10), isPositive: diff >= 0 };
}

export function scoreToColor(score: number): string {
  if (score >= 80) return "hsl(142, 71%, 45%)";  // green
  if (score >= 60) return "hsl(221, 83%, 53%)";  // blue
  if (score >= 40) return "hsl(38, 92%, 50%)";   // amber
  return "hsl(0, 84%, 60%)";                      // red
}

export function downloadBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

export function capitalize(s: string): string {
  return s.charAt(0).toUpperCase() + s.slice(1);
}
