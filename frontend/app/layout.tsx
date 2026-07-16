import type { Metadata } from "next"
import { AuthProvider } from "@/lib/auth-context"
import config from "@/lib/config"
import "./globals.css"

export const metadata: Metadata = {
  title: config.appName,
}

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="fr">
      <body className="bg-gray-50 text-gray-900">
        <AuthProvider>{children}</AuthProvider>
      </body>
    </html>
  )
}
