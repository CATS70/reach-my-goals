import config from "./config"

/**
 * Sous-ensemble minimal de l'API `chrome.runtime` utilisée ici (FR-053). Le CRM web
 * n'a pas besoin de plus : envoyer un message à l'extension, sans attendre de réponse.
 */
interface ChromeRuntimeLike {
  sendMessage?: (extensionId: string, message: unknown) => void
}

declare global {
  interface Window {
    chrome?: { runtime?: ChromeRuntimeLike }
  }
}

export interface ContextTokenMessage {
  type: "reach-my-goals:context-token"
  token: string
}

/**
 * Transmet le JWT de contexte à l'extension Chrome (FR-053), par message page→extension.
 *
 * Ne fait rien (silencieusement) si `NEXT_PUBLIC_EXTENSION_ID` n'est pas configuré ou si
 * l'API `chrome.runtime` n'est pas disponible (navigateur autre que Chrome, extension non
 * installée) : ce n'est pas une erreur bloquante, l'utilisateur peut toujours naviguer et
 * capturer manuellement plus tard si l'extension le permet autrement.
 */
export function sendContextTokenToExtension(token: string): void {
  const sendMessage = window.chrome?.runtime?.sendMessage
  if (!sendMessage || !config.extensionId) return

  const message: ContextTokenMessage = { type: "reach-my-goals:context-token", token }
  try {
    sendMessage(config.extensionId, message)
  } catch {
    // L'extension n'est peut-être pas installée / pas accessible depuis cette origine —
    // ne bloque pas le reste du flux (ouverture de l'onglet de recherche).
  }
}
