import * as React from "react";
import { cn } from "@/lib/utils";

export const Input = React.forwardRef<
  HTMLInputElement,
  React.InputHTMLAttributes<HTMLInputElement>
>(({ className, ...props }, ref) => (
  <input
    ref={ref}
    className={cn(
      "flex h-9 w-full rounded-lg border border-[var(--cg-border)] bg-[var(--cg-surface)] px-3 py-1.5 text-sm text-[var(--cg-text)] placeholder:text-[var(--cg-text-muted)]/75 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--cg-primary)]/30 focus-visible:border-[var(--cg-primary)] disabled:cursor-not-allowed disabled:opacity-50 transition-colors",
      className
    )}
    {...props}
  />
));
Input.displayName = "Input";

export interface SelectProps extends React.SelectHTMLAttributes<HTMLSelectElement> {}

export const Select = React.forwardRef<HTMLSelectElement, SelectProps>(
  ({ className, children, ...props }, ref) => (
    <select
      ref={ref}
      className={cn(
        "flex h-9 rounded-lg border border-[var(--cg-border)] bg-[var(--cg-surface)] px-3 py-1.5 text-sm text-[var(--cg-text)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--cg-primary)]/30 focus-visible:border-[var(--cg-primary)] transition-colors",
        className
      )}
      {...props}
    >
      {children}
    </select>
  )
);
Select.displayName = "Select";
