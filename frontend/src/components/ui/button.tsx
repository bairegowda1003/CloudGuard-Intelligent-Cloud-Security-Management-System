import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const buttonVariants = cva(
  "inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-lg text-sm font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--cg-primary)]/40 disabled:pointer-events-none disabled:opacity-50",
  {
    variants: {
      variant: {
        default:
          "bg-[var(--cg-primary)] text-[#FFFFFF] hover:bg-[var(--cg-primary-hover)] shadow-sm font-semibold",
        secondary:
          "bg-[var(--cg-surface)] text-[var(--cg-text)] border border-[var(--cg-border)] hover:bg-[var(--cg-elevated)] hover:border-[var(--cg-primary)]/40",
        outline:
          "border border-[var(--cg-border)] bg-transparent text-[var(--cg-text)] hover:bg-[var(--cg-elevated)]",
        ghost:
          "text-[var(--cg-text-muted)] hover:text-[var(--cg-text)] hover:bg-[var(--cg-elevated)]",
        destructive:
          "bg-[var(--cg-critical)]/12 text-[var(--cg-critical-text)] border border-[var(--cg-critical)]/35 hover:bg-[var(--cg-critical)]/20",
      },
      size: {
        default: "h-9 px-4 py-2",
        sm: "h-8 rounded-lg px-3 text-xs",
        lg: "h-10 rounded-xl px-5 text-sm",
        icon: "h-9 w-9",
      },
    },
    defaultVariants: {
      variant: "default",
      size: "default",
    },
  }
);

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, ...props }, ref) => (
    <button
      ref={ref}
      className={cn(buttonVariants({ variant, size }), className)}
      {...props}
    />
  )
);
Button.displayName = "Button";
