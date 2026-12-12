import { useReducedMotion } from "motion/react";
import { useTheme } from "@/context/ThemeContext";
import { cn } from "@/lib/utils";

interface CloudGuardInfrastructure3DProps {
  variant?: "hero" | "compact" | "mini";
  size?: "sm" | "md" | "lg";
  className?: string;
}

function ComputeModule({
  cx,
  cy,
  accentColor,
  moduleClass,
  prefersReducedMotion,
  isDark,
  rackOffset = 0,
}: {
  cx: number;
  cy: number;
  accentColor: string;
  moduleClass: string;
  prefersReducedMotion: boolean | null;
  isDark: boolean;
  rackOffset?: number;
}) {
  const w = 52;
  const h = 26;
  const d = 34;

  const topPts = `${cx},${cy - h} ${cx + w},${cy} ${cx},${cy + h} ${cx - w},${cy}`;
  const leftPts = `${cx - w},${cy} ${cx},${cy + h} ${cx},${cy + h + d} ${cx - w},${cy + d}`;
  const rightPts = `${cx + w},${cy} ${cx},${cy + h} ${cx},${cy + h + d} ${cx + w},${cy + d}`;

  const topStroke = isDark ? "#354B6B" : "#FFFFFF";
  const leftStroke = isDark ? "#293B53" : "#C7D3E3";
  const rightStroke = isDark ? "#0B1220" : "#243B58";
  const bayFill = isDark ? "#101B2B" : "#EEF3F9";
  const bayStroke = isDark ? "#293B53" : "#CBD5E1";
  const louverColor = isDark ? "#64748B" : "#94A3B8";
  const shadowOpacity = isDark ? "0.38" : "0.08";

  return (
    <g className={!prefersReducedMotion ? moduleClass : undefined}>
      {/* Ground shadow beneath module */}
      <polygon
        points={`${cx},${cy + d + 12} ${cx + w * 0.92},${cy + h + d + 10} ${cx},${cy + h * 2 + d + 10} ${cx - w * 0.92},${cy + h + d + 10}`}
        fill="#070C16"
        fillOpacity={shadowOpacity}
      />
      <polygon
        points={leftPts}
        fill="url(#infra-face-left)"
        stroke={leftStroke}
        strokeWidth="1"
        strokeLinejoin="round"
      />
      <polygon
        points={rightPts}
        fill="url(#infra-face-right)"
        stroke={rightStroke}
        strokeWidth="1"
        strokeLinejoin="round"
      />
      <polygon
        points={topPts}
        fill="url(#infra-face-top)"
        stroke={topStroke}
        strokeWidth="1.2"
        strokeLinejoin="round"
      />
      {/* Recessed inner top bay */}
      <polygon
        points={`${cx},${cy - h + 7} ${cx + w - 14},${cy} ${cx},${cy + h - 7} ${cx - w + 14},${cy}`}
        fill={bayFill}
        stroke={bayStroke}
        strokeWidth="0.8"
      />
      {/* Illuminated optical indicator bar */}
      <line
        x1={cx - 18}
        y1={cy + 2}
        x2={cx + 2}
        y2={cy + 12}
        stroke={accentColor}
        strokeWidth="2.6"
        strokeLinecap="round"
      />
      {/* Server blade louvers */}
      <line
        x1={cx + 10}
        y1={cy + h + 4 + rackOffset}
        x2={cx + w - 10}
        y2={cy + 12 + rackOffset}
        stroke={louverColor}
        strokeOpacity="0.45"
        strokeWidth="1.4"
        strokeLinecap="round"
      />
      <line
        x1={cx + 10}
        y1={cy + h + 13 + rackOffset}
        x2={cx + w - 10}
        y2={cy + 21 + rackOffset}
        stroke={louverColor}
        strokeOpacity="0.45"
        strokeWidth="1.4"
        strokeLinecap="round"
      />
      <circle
        cx={cx - 14}
        cy={cy + h + 4}
        r="2.8"
        fill={accentColor}
        className={!prefersReducedMotion ? "infra-node-beacon" : undefined}
      />
    </g>
  );
}

/**
 * The Cloud Infrastructure Engine — Original 3D Isometric Infrastructure Visual.
 * Automatically adapts surface tone and lighting between Light and Dark modes,
 * with subtle, smooth animations that respect prefers-reduced-motion.
 */
export function CloudGuardInfrastructure3D({
  variant = "hero",
  size = "lg",
  className,
}: CloudGuardInfrastructure3DProps) {
  const prefersReducedMotion = useReducedMotion();
  const { resolvedTheme } = useTheme();
  const isDark = resolvedTheme === "dark";

  const cobalt = isDark ? "#6685FF" : "#315CF5";
  const aqua = isDark ? "#35C6D5" : "#20B8C9";

  if (variant === "mini") {
    const dim =
      size === "sm"
        ? "h-8 w-8"
        : size === "md"
          ? "h-10 w-10"
          : "h-12 w-12";

    return (
      <div
        className={cn(
          "relative flex shrink-0 items-center justify-center rounded-xl border border-[#293B53]/30 bg-[#152B46] shadow-sm",
          dim,
          className
        )}
        role="img"
        aria-label="CloudGuard infrastructure mark"
      >
        <svg viewBox="0 0 40 40" fill="none" className="h-[74%] w-[74%]" aria-hidden="true">
          <polygon
            points="20,21 33,27 20,33 7,27"
            fill="#243B58"
            stroke="#35C6D5"
            strokeWidth="1.2"
            strokeLinejoin="round"
          />
          <polygon points="20,7 31,12.5 20,18 9,12.5" fill="#F1F5F9" />
          <polygon points="9,12.5 20,18 20,25.5 9,20" fill="#315CF5" />
          <polygon points="31,12.5 20,18 20,25.5 31,20" fill="#20B8C9" />
          <circle cx="20" cy="12.5" r="2.2" fill="#315CF5" />
        </svg>
      </div>
    );
  }

  const maxW = variant === "compact" ? "max-w-[390px]" : "max-w-[560px]";

  return (
    <div
      className={cn("relative flex w-full items-center justify-center select-none", className)}
      role="img"
      aria-label="3D Cloud Infrastructure Engine showing interconnected compute modules and central core"
    >
      <div
        className={cn(
          "relative w-full aspect-[6/5]",
          maxW,
          !prefersReducedMotion && "infra-stage-3d"
        )}
      >
        <svg
          viewBox="0 0 600 500"
          fill="none"
          className="h-full w-full overflow-visible"
        >
          <defs>
            <linearGradient id="infra-deck-top" x1="120" y1="120" x2="480" y2="390" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor={isDark ? "#1B2B42" : "#FFFFFF"} />
              <stop offset="65%" stopColor={isDark ? "#152238" : "#EEF3F9"} />
              <stop offset="100%" stopColor={isDark ? "#101B2B" : "#E1E8F2"} />
            </linearGradient>
            <linearGradient id="infra-face-top" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor={isDark ? "#243754" : "#FFFFFF"} />
              <stop offset="100%" stopColor={isDark ? "#1B2B42" : "#E8EFF8"} />
            </linearGradient>
            <linearGradient id="infra-face-left" x1="0%" y1="0%" x2="0%" y2="100%">
              <stop offset="0%" stopColor={isDark ? "#18273E" : "#DCE6F3"} />
              <stop offset="100%" stopColor={isDark ? "#121E31" : "#C1CFE2"} />
            </linearGradient>
            <linearGradient id="infra-face-right" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor={isDark ? "#101B2B" : "#243B58"} />
              <stop offset="100%" stopColor={isDark ? "#0A111D" : "#152B46"} />
            </linearGradient>
            <linearGradient id="infra-core-top" x1="240" y1="130" x2="360" y2="230" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor={isDark ? "#283D5C" : "#FFFFFF"} />
              <stop offset="100%" stopColor={isDark ? "#1B2B42" : "#DDE7F4"} />
            </linearGradient>
            <linearGradient id="infra-core-collar" x1="230" y1="210" x2="370" y2="290" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor={cobalt} />
              <stop offset="100%" stopColor={aqua} />
            </linearGradient>
            <radialGradient id="infra-env-shadow" cx="50%" cy="50%" r="50%">
              <stop offset="0%" stopColor={isDark ? "#03060C" : "#152B46"} stopOpacity={isDark ? "0.55" : "0.15"} />
              <stop offset="70%" stopColor={isDark ? "#03060C" : "#152B46"} stopOpacity={isDark ? "0.2" : "0.05"} />
              <stop offset="100%" stopColor={isDark ? "#03060C" : "#152B46"} stopOpacity="0" />
            </radialGradient>
          </defs>

          {/* Ground Environmental Shadow */}
          <ellipse cx="300" cy="402" rx="225" ry="62" fill="url(#infra-env-shadow)" />

          {/* Structural Base Infrastructure Plinth */}
          <g>
            <polygon
              points="76,268 300,382 300,398 76,284"
              fill={isDark ? "#152238" : "#C7D3E3"}
              stroke={isDark ? "#293B53" : "#B4C3D7"}
              strokeWidth="1"
              strokeLinejoin="round"
            />
            <polygon
              points="524,268 300,382 300,398 524,284"
              fill={isDark ? "#0D1626" : "#1E3552"}
              stroke={isDark ? "#1B2B42" : "#152B46"}
              strokeWidth="1"
              strokeLinejoin="round"
            />
            <polygon
              points="300,154 524,268 300,382 76,268"
              fill="url(#infra-deck-top)"
              stroke={isDark ? "#293B53" : "#D5DFEC"}
              strokeWidth="1.5"
              strokeLinejoin="round"
            />
            <polygon
              points="300,178 476,268 300,358 124,268"
              fill="none"
              stroke={isDark ? "#293B53" : "#CBD5E1"}
              strokeOpacity={isDark ? "0.85" : "0.7"}
              strokeWidth="1"
              strokeDasharray="4 5"
            />
          </g>

          {/* Subtle Optical Data Pathways */}
          <g>
            <path
              d="M196,216 L262,250 M404,216 L338,250 M196,316 L262,282 M404,316 L338,282"
              stroke={cobalt}
              strokeOpacity={isDark ? "0.24" : "0.16"}
              strokeWidth="4"
              strokeLinecap="round"
            />

            <path
              d="M196,216 L262,250"
              stroke={cobalt}
              strokeWidth="2.2"
              strokeLinecap="round"
              className={!prefersReducedMotion ? "infra-pathway" : undefined}
            />
            <path
              d="M404,216 L338,250"
              stroke={aqua}
              strokeWidth="2.2"
              strokeLinecap="round"
              className={!prefersReducedMotion ? "infra-pathway-delay" : undefined}
            />
            <path
              d="M196,316 L262,282"
              stroke={aqua}
              strokeWidth="2.2"
              strokeLinecap="round"
              className={!prefersReducedMotion ? "infra-pathway-delay" : undefined}
            />
            <path
              d="M404,316 L338,282"
              stroke={cobalt}
              strokeWidth="2.2"
              strokeLinecap="round"
              className={!prefersReducedMotion ? "infra-pathway" : undefined}
            />

            {!prefersReducedMotion && (
              <>
                <circle r="3.2" fill={cobalt} opacity="0">
                  <animateMotion dur="4.2s" begin="0s" repeatCount="indefinite" path="M196,216 L262,250" />
                  <animate attributeName="opacity" values="0;0.95;0.95;0" keyTimes="0;0.15;0.85;1" dur="4.2s" begin="0s" repeatCount="indefinite" />
                </circle>
                <circle r="3.2" fill={aqua} opacity="0">
                  <animateMotion dur="4.2s" begin="1.05s" repeatCount="indefinite" path="M404,216 L338,250" />
                  <animate attributeName="opacity" values="0;0.95;0.95;0" keyTimes="0;0.15;0.85;1" dur="4.2s" begin="1.05s" repeatCount="indefinite" />
                </circle>
                <circle r="3.2" fill={aqua} opacity="0">
                  <animateMotion dur="4.2s" begin="2.1s" repeatCount="indefinite" path="M196,316 L262,282" />
                  <animate attributeName="opacity" values="0;0.95;0.95;0" keyTimes="0;0.15;0.85;1" dur="4.2s" begin="2.1s" repeatCount="indefinite" />
                </circle>
                <circle r="3.2" fill={cobalt} opacity="0">
                  <animateMotion dur="4.2s" begin="3.15s" repeatCount="indefinite" path="M404,316 L338,282" />
                  <animate attributeName="opacity" values="0;0.95;0.95;0" keyTimes="0;0.15;0.85;1" dur="4.2s" begin="3.15s" repeatCount="indefinite" />
                </circle>
              </>
            )}
          </g>

          {/* Back Compute Modules */}
          <ComputeModule
            cx={182}
            cy={182}
            accentColor={cobalt}
            moduleClass="infra-mod-nw"
            prefersReducedMotion={prefersReducedMotion}
            isDark={isDark}
          />
          <ComputeModule
            cx={418}
            cy={182}
            accentColor={aqua}
            moduleClass="infra-mod-ne"
            prefersReducedMotion={prefersReducedMotion}
            isDark={isDark}
          />

          {/* Central Computational Core */}
          <g className={!prefersReducedMotion ? "infra-core-stack" : undefined}>
            <polygon
              points="300,224 374,262 300,300 226,262"
              fill={isDark ? "#050A14" : "#152B46"}
              fillOpacity={isDark ? "0.45" : "0.12"}
            />
            <polygon
              points="232,244 300,278 300,304 232,270"
              fill={isDark ? "#1B2B42" : "#243B58"}
              stroke={isDark ? "#293B53" : "#152B46"}
              strokeWidth="1"
              strokeLinejoin="round"
            />
            <polygon
              points="368,244 300,278 300,304 368,270"
              fill={isDark ? "#101B2B" : "#152B46"}
              stroke={isDark ? "#0B1220" : "#0F2036"}
              strokeWidth="1"
              strokeLinejoin="round"
            />
            <polygon
              points="300,210 368,244 300,278 232,244"
              fill={isDark ? "#243754" : "#314C6E"}
              stroke={isDark ? "#354B6B" : "#47668D"}
              strokeWidth="1"
            />

            {/* Mid Optical Core Chamber */}
            <polygon
              points="242,216 300,246 300,266 242,236"
              fill={cobalt}
              fillOpacity="0.88"
            />
            <polygon
              points="358,216 300,246 300,266 358,236"
              fill={aqua}
              fillOpacity="0.9"
            />

            {/* Upper Precision Cap */}
            <polygon
              points="240,186 300,216 300,236 240,206"
              fill="url(#infra-face-left)"
              stroke={isDark ? "#293B53" : "#CBD5E1"}
              strokeWidth="1"
              strokeLinejoin="round"
            />
            <polygon
              points="360,186 300,216 300,236 360,206"
              fill="url(#infra-face-right)"
              stroke={isDark ? "#0B1220" : "#152B46"}
              strokeWidth="1"
              strokeLinejoin="round"
            />
            <polygon
              points="300,156 360,186 300,216 240,186"
              fill="url(#infra-core-top)"
              stroke={isDark ? "#354B6B" : "#FFFFFF"}
              strokeWidth="1.4"
              strokeLinejoin="round"
            />

            <ellipse
              cx="300"
              cy="186"
              rx="26"
              ry="13"
              fill={isDark ? "#0B1220" : "#152B46"}
              stroke="url(#infra-core-collar)"
              strokeWidth="2.5"
            />
            <ellipse
              cx="300"
              cy="186"
              rx="12"
              ry="6"
              fill={aqua}
              className={!prefersReducedMotion ? "infra-node-beacon" : undefined}
            />
            <ellipse cx="300" cy="186" rx="5" ry="2.5" fill="#F1F5F9" />
          </g>

          {/* Front Compute Modules */}
          <ComputeModule
            cx={182}
            cy={290}
            accentColor={aqua}
            moduleClass="infra-mod-sw"
            prefersReducedMotion={prefersReducedMotion}
            isDark={isDark}
            rackOffset={1}
          />
          <ComputeModule
            cx={418}
            cy={290}
            accentColor={cobalt}
            moduleClass="infra-mod-se"
            prefersReducedMotion={prefersReducedMotion}
            isDark={isDark}
            rackOffset={1}
          />

          {/* Junction Nodes */}
          <g>
            <circle cx="262" cy="250" r="3.4" fill={cobalt} className={!prefersReducedMotion ? "infra-node-beacon" : undefined} />
            <circle cx="338" cy="250" r="3.4" fill={aqua} className={!prefersReducedMotion ? "infra-node-beacon" : undefined} />
            <circle cx="262" cy="282" r="3.4" fill={aqua} className={!prefersReducedMotion ? "infra-node-beacon" : undefined} />
            <circle cx="338" cy="282" r="3.4" fill={cobalt} className={!prefersReducedMotion ? "infra-node-beacon" : undefined} />
          </g>
        </svg>
      </div>
    </div>
  );
}
