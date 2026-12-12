import * as Tooltip from "@radix-ui/react-tooltip";
import { Moon, Sun } from "lucide-react";
import { useTheme } from "@/context/ThemeContext";
import { cn } from "@/lib/utils";

export function ThemeToggle({ className }: { className?: string }) {
  const { resolvedTheme, toggleTheme } = useTheme();
  const isDark = resolvedTheme === "dark";
  const label = isDark ? "Switch to Light theme" : "Switch to Dark theme";

  return (
    <Tooltip.Provider delayDuration={150}>
      <Tooltip.Root>
        <Tooltip.Trigger asChild>
          <button
            type="button"
            onClick={toggleTheme}
            aria-label={label}
            title={label}
            className={cn(
              "inline-flex h-9 w-9 items-center justify-center rounded-lg border border-[var(--cg-border)] bg-[var(--cg-surface)] text-[var(--cg-text-muted)] hover:border-[var(--cg-primary)] hover:text-[var(--cg-text)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--cg-primary)]/40 transition-colors",
              className
            )}
          >
            {isDark ? (
              <Sun className="h-4 w-4 text-[#F2B84B]" />
            ) : (
              <Moon className="h-4 w-4 text-[#315CF5]" />
            )}
          </button>
        </Tooltip.Trigger>
        <Tooltip.Portal>
          <Tooltip.Content
            side="bottom"
            sideOffset={6}
            className="z-50 rounded-md border border-[var(--cg-border)] bg-[var(--cg-elevated)] px-2.5 py-1 text-xs font-medium text-[var(--cg-text)] shadow-md"
          >
            {label}
            <Tooltip.Arrow className="fill-[var(--cg-elevated)]" />
          </Tooltip.Content>
        </Tooltip.Portal>
      </Tooltip.Root>
    </Tooltip.Provider>
  );
}
