import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  PieChart, Pie, Cell, Tooltip, ResponsiveContainer, Legend,
  BarChart, Bar, XAxis, YAxis, CartesianGrid,
} from "recharts";
import { motion } from "framer-motion";
import { DollarSign, TrendingDown, TrendingUp, Upload, Plus } from "lucide-react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { dashboardApi, integrationsApi } from "@/lib/api";
import type { FinanceMetrics } from "@/types";
import { formatCurrency, cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog";

const COLORS = ["#6366f1", "#22c55e", "#f59e0b", "#ef4444", "#8b5cf6", "#06b6d4", "#ec4899", "#84cc16"];

const expenseSchema = z.object({
  amount: z.coerce.number().positive(),
  category: z.string().min(1),
  description: z.string().optional(),
  transaction_date: z.string().min(1),
});

type ExpenseForm = z.infer<typeof expenseSchema>;

const CATEGORIES = ["food", "transport", "shopping", "subscriptions", "education", "bills", "health", "entertainment", "other"];

export default function Finance() {
  const qc = useQueryClient();
  const [dialogOpen, setDialogOpen] = useState(false);

  const { data: metrics } = useQuery<FinanceMetrics>({
    queryKey: ["finance-metrics"],
    queryFn: () => dashboardApi.financeMetrics().then((r) => r.data),
  });

  const { register, handleSubmit, setValue, reset, formState: { errors } } = useForm<ExpenseForm>({
    resolver: zodResolver(expenseSchema),
  });

  const addExpenseMutation = useMutation({
    mutationFn: (data: ExpenseForm) => dashboardApi.addExpense(data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["finance-metrics"] });
      reset();
      setDialogOpen(false);
    },
  });

  const uploadCsvMutation = useMutation({
    mutationFn: (file: File) => integrationsApi.uploadExpenseCsv(file),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["finance-metrics"] }),
  });

  const pieData = metrics
    ? Object.entries(metrics.by_category).map(([name, value]) => ({ name, value }))
    : [];

  return (
    <div className="p-6 space-y-6 max-w-7xl">
      {/* Action bar */}
      <div className="flex items-center gap-3 justify-end">
        <label className="cursor-pointer">
          <Button variant="outline" size="sm" asChild>
            <span><Upload className="w-4 h-4 mr-2" /> Import CSV</span>
          </Button>
          <input
            type="file"
            accept=".csv"
            className="hidden"
            onChange={(e) => e.target.files?.[0] && uploadCsvMutation.mutate(e.target.files[0])}
          />
        </label>
        <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
          <DialogTrigger asChild>
            <Button size="sm"><Plus className="w-4 h-4 mr-2" /> Add Expense</Button>
          </DialogTrigger>
          <DialogContent>
            <DialogHeader><DialogTitle>Add Expense</DialogTitle></DialogHeader>
            <form onSubmit={handleSubmit((data) => addExpenseMutation.mutate(data))} className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <Label>Amount</Label>
                  <Input {...register("amount")} type="number" step="0.01" placeholder="0.00" />
                  {errors.amount && <p className="text-xs text-destructive mt-1">{errors.amount.message}</p>}
                </div>
                <div>
                  <Label>Date</Label>
                  <Input {...register("transaction_date")} type="date" />
                </div>
              </div>
              <div>
                <Label>Category</Label>
                <Select onValueChange={(v) => setValue("category", v)}>
                  <SelectTrigger><SelectValue placeholder="Select category" /></SelectTrigger>
                  <SelectContent>
                    {CATEGORIES.map((c) => (
                      <SelectItem key={c} value={c}>{c.charAt(0).toUpperCase() + c.slice(1)}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <div>
                <Label>Description (optional)</Label>
                <Input {...register("description")} placeholder="e.g. Lunch at office" />
              </div>
              <Button type="submit" className="w-full" disabled={addExpenseMutation.isPending}>
                {addExpenseMutation.isPending ? "Saving..." : "Save Expense"}
              </Button>
            </form>
          </DialogContent>
        </Dialog>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: "Total Spent", value: metrics ? formatCurrency(metrics.total_spent) : "—", icon: DollarSign, color: "#ef4444" },
          { label: "Subscriptions", value: metrics ? formatCurrency(metrics.subscription_total) : "—", icon: TrendingDown, color: "#f59e0b" },
          { label: "MoM Change", value: metrics ? `${metrics.month_over_month_change_pct > 0 ? "+" : ""}${metrics.month_over_month_change_pct}%` : "—", icon: TrendingUp, color: metrics?.month_over_month_change_pct && metrics.month_over_month_change_pct > 0 ? "#ef4444" : "#22c55e" },
          { label: "Biggest Category", value: metrics?.largest_category ?? "—", icon: DollarSign, color: "#6366f1" },
        ].map(({ label, value, icon: Icon, color }, i) => (
          <motion.div key={label} initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.05 }}
            className="bg-card border border-border rounded-xl p-4 flex items-center gap-4"
          >
            <div className="w-10 h-10 rounded-lg flex items-center justify-center" style={{ background: `${color}20` }}>
              <Icon className="w-5 h-5" style={{ color }} />
            </div>
            <div>
              <p className="text-xl font-bold">{value}</p>
              <p className="text-xs text-muted-foreground">{label}</p>
            </div>
          </motion.div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Pie chart */}
        <div className="bg-card border border-border rounded-xl p-5">
          <h3 className="text-sm font-semibold mb-4">Spending by Category</h3>
          {pieData.length > 0 ? (
            <ResponsiveContainer width="100%" height={280}>
              <PieChart>
                <Pie data={pieData} cx="50%" cy="50%" innerRadius={70} outerRadius={110} paddingAngle={3} dataKey="value">
                  {pieData.map((_, i) => (
                    <Cell key={i} fill={COLORS[i % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip
                  formatter={(v: number) => formatCurrency(v)}
                  contentStyle={{ backgroundColor: "hsl(var(--card))", border: "1px solid hsl(var(--border))", borderRadius: 8 }}
                />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex items-center justify-center h-60 text-muted-foreground text-sm">
              No expense data yet. Add expenses above.
            </div>
          )}
        </div>

        {/* Category bar */}
        <div className="bg-card border border-border rounded-xl p-5">
          <h3 className="text-sm font-semibold mb-4">Category Breakdown</h3>
          {pieData.length > 0 ? (
            <ResponsiveContainer width="100%" height={280}>
              <BarChart data={pieData} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="hsl(var(--border))" />
                <XAxis type="number" tickFormatter={(v) => `$${v}`} tick={{ fontSize: 11 }} tickLine={false} axisLine={false} />
                <YAxis dataKey="name" type="category" tick={{ fontSize: 11 }} tickLine={false} axisLine={false} width={90} />
                <Tooltip formatter={(v: number) => formatCurrency(v)} contentStyle={{ backgroundColor: "hsl(var(--card))", border: "1px solid hsl(var(--border))", borderRadius: 8 }} />
                <Bar dataKey="value" radius={[0, 4, 4, 0]}>
                  {pieData.map((_, i) => (
                    <Cell key={i} fill={COLORS[i % COLORS.length]} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex items-center justify-center h-60 text-muted-foreground text-sm">
              Add expenses to see breakdown.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
