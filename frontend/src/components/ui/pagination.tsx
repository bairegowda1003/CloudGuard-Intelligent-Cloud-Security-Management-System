import { ChevronLeft, ChevronRight } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Select } from "@/components/ui/input";

interface TablePaginationProps {
  page: number;
  pageSize: number;
  total: number;
  totalPages: number;
  onPageChange: (nextPage: number) => void;
  onPageSizeChange: (nextPageSize: number) => void;
  pageSizeOptions?: number[];
}

export function TablePagination({
  page,
  pageSize,
  total,
  totalPages,
  onPageChange,
  onPageSizeChange,
  pageSizeOptions = [5, 10, 20, 50],
}: TablePaginationProps) {
  if (total === 0) {
    return null;
  }

  const start = (page - 1) * pageSize + 1;
  const end = Math.min(total, page * pageSize);

  return (
    <div className="mt-4 flex flex-col gap-3 border-t border-[var(--cg-border)] pt-3.5 text-xs text-[var(--cg-text-muted)] sm:flex-row sm:items-center sm:justify-between">
      <div className="flex flex-wrap items-center gap-3">
        <span>
          Showing{" "}
          <strong className="font-semibold text-[var(--cg-text)]">
            {start}–{end}
          </strong>{" "}
          of{" "}
          <strong className="font-semibold text-[var(--cg-text)]">{total}</strong>{" "}
          records
        </span>

        <div className="flex items-center gap-1.5">
          <label htmlFor="cg-page-size" className="text-[11px]">
            Rows:
          </label>
          <Select
            id="cg-page-size"
            value={String(pageSize)}
            onChange={(e) => onPageSizeChange(Number(e.target.value))}
            aria-label="Rows per page"
            className="h-8 w-20 text-xs"
          >
            {pageSizeOptions.map((opt) => (
              <option key={opt} value={String(opt)}>
                {opt}
              </option>
            ))}
          </Select>
        </div>
      </div>

      <div className="flex items-center gap-1.5">
        <Button
          variant="secondary"
          size="sm"
          disabled={page <= 1}
          onClick={() => onPageChange(page - 1)}
          aria-label="Previous page"
        >
          <ChevronLeft className="h-3.5 w-3.5" />
          Prev
        </Button>

        {totalPages <= 5 ? (
          Array.from({ length: totalPages }, (_, idx) => idx + 1).map((num) => (
            <button
              key={num}
              type="button"
              onClick={() => onPageChange(num)}
              aria-current={num === page ? "page" : undefined}
              className={`h-8 min-w-[2rem] rounded-lg border px-2 font-mono text-xs font-semibold transition-colors ${
                num === page
                  ? "border-[var(--cg-primary)] bg-[var(--cg-primary)] text-[#FFFFFF]"
                  : "border-[var(--cg-border)] bg-[var(--cg-surface)] text-[var(--cg-text-muted)] hover:text-[var(--cg-text)]"
              }`}
            >
              {num}
            </button>
          ))
        ) : (
          <span className="px-2 font-mono text-[11px] font-medium text-[var(--cg-text)]">
            Page {page} of {totalPages}
          </span>
        )}

        <Button
          variant="secondary"
          size="sm"
          disabled={page >= totalPages}
          onClick={() => onPageChange(page + 1)}
          aria-label="Next page"
        >
          Next
          <ChevronRight className="h-3.5 w-3.5" />
        </Button>
      </div>
    </div>
  );
}
