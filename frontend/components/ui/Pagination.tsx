import { Button } from "@/components/ui/Button"

type Props = Readonly<{
  page: number
  pages: number
  total: number
  onPage: (p: number) => void
}>

export function Pagination({ page, pages, total, onPage }: Props) {
  if (pages <= 1) return null
  return (
    <div className="flex items-center gap-3 text-sm text-gray-600">
      <Button variant="secondary" disabled={page <= 1} onClick={() => onPage(page - 1)}>
        ‹ Précédent
      </Button>
      <span>
        Page {page} / {pages} ({total} élément{total > 1 ? "s" : ""})
      </span>
      <Button variant="secondary" disabled={page >= pages} onClick={() => onPage(page + 1)}>
        Suivant ›
      </Button>
    </div>
  )
}
