const config = {
  apiUrl: process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000",
  appName: process.env.NEXT_PUBLIC_APP_NAME ?? "Reach My Goals",
  // Identifiant de l'extension Chrome (FR-053) — destinataire de chrome.runtime.sendMessage.
  // Vide par défaut : dans ce cas, aucun message n'est envoyé (voir lib/chrome-extension.ts).
  extensionId: process.env.NEXT_PUBLIC_EXTENSION_ID ?? "",
} as const

export default config
