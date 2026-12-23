import type { Metadata } from "next";
import { env } from "@/lib/env";
import { AuthProviderClient } from "@/components/auth/AuthProviderClient";
import { QueryProvider } from "@/components/common/QueryProvider";
import "@/styles/globals.css";

export const metadata: Metadata = {
  title: {
    default: "URSBiz — Enterprise SaaS Business Intelligence Platform",
    template: "%s | URSBiz",
  },
  description:
    "URSBiz — Intelligent Business Platform for MSMEs & Growing Enterprises. Analyze, Predict, Grow, and Succeed.",
  metadataBase: new URL(env.appUrl),
  manifest: "/manifest.json",
  openGraph: {
    title: "URSBiz — Enterprise SaaS Business Intelligence Platform",
    description:
      "Enterprise Digital Twin, Profile Readiness Score, AI Copilot, Predictive Analytics & Government Schemes Matching for MSMEs.",
    url: env.appUrl,
    siteName: "URSBiz",
    type: "website",
  },
  icons: {
    icon: [
      { url: "/favicon.svg", type: "image/svg+xml" },
      { url: "/icon.svg", type: "image/svg+xml" },
    ],
    apple: "/icon.svg",
  },
};

import { LanguageProvider } from "@/context/language-context";

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        {/* Anti-FOUC: apply persisted theme before first paint.
            Must live here, not in a client effect, so the .dark
            class is in place before React hydrates. */}
        <script
          // eslint-disable-next-line react/no-danger
          dangerouslySetInnerHTML={{
            __html:
              "(function(){try{var t=localStorage.getItem('ursbiz.theme');" +
              "if(t==='light'){" +
              "document.documentElement.classList.remove('dark');" +
              "document.documentElement.classList.add('light');" +
              "}else{" +
              "document.documentElement.classList.remove('light');" +
              "document.documentElement.classList.add('dark');" +
              "}}catch(e){}})();",
          }}
        />
      </head>
      <body className="min-h-screen bg-background text-foreground antialiased">
        <a
          href="#main-content"
          className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-md focus:bg-primary focus:px-4 focus:py-2.5 focus:font-medium focus:text-primary-foreground focus:shadow-xl focus:outline-none focus:ring-2 focus:ring-accent"
        >
          Skip to content / ಮುಖ್ಯ ವಿಷಯಕ್ಕೆ ತೆರಳಿ
        </a>
        <AuthProviderClient>
          <QueryProvider>
            <LanguageProvider>{children}</LanguageProvider>
          </QueryProvider>
        </AuthProviderClient>
      </body>
    </html>
  );
}
