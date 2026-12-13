import Link from "next/link";
import type { Product } from "../lib/schema";

export function SiteHeader({ products, current }: { products: Product[]; current?: string }) {
  return (
    <header className="site-header">
      <Link href="/" className="brand">Daily Brew</Link>
      <nav aria-label="Products">
        {products.map((p) => (
          <Link key={p.slug} href={`/p/${p.slug}`} aria-current={p.slug === current ? "page" : undefined}>
            {p.name.replace(/^Daily Brew\s+/, "")}
          </Link>
        ))}
      </nav>
    </header>
  );
}
