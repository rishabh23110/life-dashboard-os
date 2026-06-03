import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useNavigate } from "react-router-dom";
import { useMutation } from "@tanstack/react-query";
import { CheckCircle2, Github, BookOpen, Calendar, Activity, DollarSign, ArrowRight, Loader2 } from "lucide-react";
import { dashboardApi, integrationsApi } from "@/lib/api";
import { useAuthStore } from "@/stores/authStore";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { cn } from "@/lib/utils";

interface StepConfig {
  title: string;
  description: string;
  icon: any;
  color: string;
  optional?: boolean;
}

const STEPS: StepConfig[] = [
  { title: "Google Calendar", description: "Track meetings, deep work, and study sessions automatically.", icon: Calendar, color: "#4285f4" },
  { title: "GitHub", description: "Connect your GitHub to track coding activity and consistency.", icon: Github, color: "#333" },
  { title: "LeetCode", description: "Track your problem-solving progress and streaks.", icon: BookOpen, color: "#ffa116" },
  { title: "Fitness", description: "Log workouts and sleep to track your health score.", icon: Activity, color: "#22c55e", optional: true },
  { title: "Expenses", description: "Upload CSV or manually track spending to improve financial health score.", icon: DollarSign, color: "#6366f1", optional: true },
];

export default function Onboarding() {
  const [step, setStep] = useState(0);
  const [leetcodeUsername, setLeetcodeUsername] = useState("");
  const [completed, setCompleted] = useState<Set<number>>(new Set());
  const { updateUser } = useAuthStore();
  const navigate = useNavigate();

  const connectGoogleMutation = useMutation({
    mutationFn: () => integrationsApi.googleConnect(),
    onSuccess: (res) => {
      window.location.href = res.data.authorization_url;
    },
  });

  const connectGithubMutation = useMutation({
    mutationFn: () => integrationsApi.githubConnect(),
    onSuccess: (res) => {
      window.location.href = res.data.authorization_url;
    },
  });

  const connectLeetcodeMutation = useMutation({
    mutationFn: () => integrationsApi.leetcodeConnect(leetcodeUsername),
    onSuccess: () => markComplete(),
  });

  const finishMutation = useMutation({
    mutationFn: () => dashboardApi.completeOnboarding({ timezone: Intl.DateTimeFormat().resolvedOptions().timeZone }),
    onSuccess: () => {
      updateUser({ onboarding_completed: true });
      navigate("/dashboard");
    },
  });

  const markComplete = () => {
    setCompleted((prev) => new Set([...prev, step]));
    if (step < STEPS.length - 1) {
      setStep((s) => s + 1);
    }
  };

  const handleStepAction = () => {
    if (step === 0) connectGoogleMutation.mutate();
    else if (step === 1) connectGithubMutation.mutate();
    else if (step === 2) {
      if (leetcodeUsername) connectLeetcodeMutation.mutate();
      else markComplete();
    } else markComplete();
  };

  const currentStep = STEPS[step];
  const Icon = currentStep.icon;

  return (
    <div className="min-h-screen bg-background flex items-center justify-center p-6">
      <div className="w-full max-w-2xl">
        {/* Progress */}
        <div className="flex items-center gap-2 mb-8">
          {STEPS.map((s, i) => (
            <div key={i} className={cn("flex-1 h-1.5 rounded-full transition-colors duration-300",
              completed.has(i) ? "bg-green-500" : i === step ? "bg-brand-500" : "bg-muted"
            )} />
          ))}
        </div>

        <AnimatePresence mode="wait">
          <motion.div
            key={step}
            initial={{ opacity: 0, x: 24 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -24 }}
            transition={{ duration: 0.3 }}
          >
            <div className="bg-card border border-border rounded-2xl p-8">
              <div className="flex items-center gap-4 mb-6">
                <div className="w-14 h-14 rounded-2xl flex items-center justify-center" style={{ background: `${currentStep.color}20` }}>
                  <Icon className="w-7 h-7" style={{ color: currentStep.color }} />
                </div>
                <div>
                  <div className="flex items-center gap-2">
                    <h2 className="text-xl font-bold">{currentStep.title}</h2>
                    {currentStep.optional && (
                      <span className="text-xs bg-muted text-muted-foreground px-2 py-0.5 rounded-full">Optional</span>
                    )}
                  </div>
                  <p className="text-muted-foreground text-sm">{currentStep.description}</p>
                </div>
              </div>

              {/* Step-specific UI */}
              {step === 2 && (
                <div className="mb-6">
                  <Label>LeetCode Username</Label>
                  <Input
                    className="mt-1"
                    placeholder="your-leetcode-username"
                    value={leetcodeUsername}
                    onChange={(e) => setLeetcodeUsername(e.target.value)}
                  />
                </div>
              )}

              <div className="flex gap-3">
                <Button
                  onClick={handleStepAction}
                  disabled={connectGoogleMutation.isPending || connectGithubMutation.isPending || connectLeetcodeMutation.isPending}
                  className="flex-1"
                >
                  {(connectGoogleMutation.isPending || connectGithubMutation.isPending || connectLeetcodeMutation.isPending) ? (
                    <Loader2 className="w-4 h-4 animate-spin mr-2" />
                  ) : (
                    <CheckCircle2 className="w-4 h-4 mr-2" />
                  )}
                  Connect {currentStep.title}
                </Button>

                <Button variant="outline" onClick={markComplete}>
                  Skip {currentStep.optional ? "" : "for now"}
                  <ArrowRight className="w-4 h-4 ml-2" />
                </Button>
              </div>

              {/* Completed list */}
              {completed.size > 0 && (
                <div className="mt-6 pt-4 border-t border-border">
                  <p className="text-xs text-muted-foreground mb-2">Connected ({completed.size}/{STEPS.length})</p>
                  <div className="flex flex-wrap gap-2">
                    {Array.from(completed).map((i) => {
                      const S = STEPS[i];
                      return (
                        <div key={i} className="flex items-center gap-1 text-xs bg-green-500/10 text-green-600 px-2 py-1 rounded-full">
                          <CheckCircle2 className="w-3 h-3" />
                          {S.title}
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}
            </div>
          </motion.div>
        </AnimatePresence>

        {/* Skip all */}
        <div className="text-center mt-6">
          <Button variant="ghost" size="sm" onClick={() => finishMutation.mutate()} disabled={finishMutation.isPending}>
            {finishMutation.isPending ? "Setting up..." : "Skip all & go to dashboard"}
          </Button>
        </div>
      </div>
    </div>
  );
}
