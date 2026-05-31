import * as React from "react";
import { cn } from "@/lib/utils";

// Minimal controlled tab bar (no Radix dep for POC).
interface TabsProps<T extends string> {
  value: T;
  onValueChange: (v: T) => void;
  options: { value: T; label: React.ReactNode }[];
  className?: string;
}

export function Tabs<T extends string>({ value, onValueChange, options, className }: TabsProps<T>) {
  return (
    <div
      role="tablist"
      className={cn("inline-flex items-center rounded-md bg-muted p-1 text-muted-foreground", className)}
    >
      {options.map((opt) => (
        <button
          key={opt.value}
          role="tab"
          aria-selected={value === opt.value}
          onClick={() => onValueChange(opt.value)}
          className={cn(
            "inline-flex items-center justify-center gap-1.5 rounded-sm px-3 py-1 text-sm font-medium transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring",
            value === opt.value
              ? "bg-background text-foreground shadow-sm"
              : "hover:text-foreground"
          )}
        >
          {opt.label}
        </button>
      ))}
    </div>
  );
}
