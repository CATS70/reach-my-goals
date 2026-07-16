"use client"

export default function GlobalError({
  error: _error,
  reset,
}: Readonly<{ error: Error; reset: () => void }>) {
  return (
    <html lang="fr">
      <body>
        <div className="flex min-h-screen flex-col items-center justify-center gap-4">
          <h2 className="text-lg font-semibold">Une erreur est survenue</h2>
          <button type="button" onClick={reset} className="btn-primary">
            Réessayer
          </button>
        </div>
      </body>
    </html>
  )
}
