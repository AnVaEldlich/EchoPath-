import type { Metadata, Viewport } from "next";
import { Nunito } from "next/font/google";

import { Providers } from "./providers";
import "./globals.css";

const nunito = Nunito({ variable: "--font-sans", subsets: ["latin"] });

export const metadata: Metadata = {
  title: { default: "EchoPath", template: "%s · EchoPath" },
  description: "Speak English every day until you reach C1, then go all the way to C2.",
};

export const viewport: Viewport = {
  themeColor: "#6d4af0",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${nunito.variable} h-full antialiased`}>
      <body className="flex min-h-full flex-col">
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
