/* NIVA · web/app/layout.tsx · Owner @Aashish (Part 4). Root layout; keep it plain.
 * Accessibility: lang attribute, readable base font size (18px) for reception staff. */
export const metadata = { title: "Niva · Reception" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body style={{ fontFamily: "system-ui, sans-serif", fontSize: 18, margin: 0 }}>{children}</body>
    </html>
  );
}
