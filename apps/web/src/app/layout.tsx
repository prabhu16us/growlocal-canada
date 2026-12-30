import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "GrowLocal Canada | Home Services Growth Intelligence",
  description:
    "Know where your next customer comes from. Understand what turns them into revenue.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="min-h-screen antialiased">{children}</body>
    </html>
  );
}
