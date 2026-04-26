import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "UNMAPPED",
  description:
    "Open infrastructure for skills-to-opportunity matching in low- and middle-income countries.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="min-h-screen">{children}</body>
    </html>
  );
}
