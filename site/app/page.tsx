import Link from "next/link";
import { BottleArt } from "../components/BottleArt";
import { SiteHeader } from "../components/SiteHeader";
import { formatMoney } from "../lib/format";
import { loadProducts } from "../lib/products";

export default function Home() {
  const products = loadProducts();
  return (
    <div className="page" style={{ ["--bg" as string]: "#1a1109", ["--ink" as string]: "#fff4e6", ["--accent" as string]: "#ff8a1f", ["--card" as string]: "#2a1c11" }}>
      <SiteHeader products={products} />
      <main>
        <section className="section">
          <h1 className="home-h">Pick your brew</h1>
          <div className="cards">
            {products.map((p) => (
              <Link key={p.slug} href={`/p/${p.slug}`} className="card product-card" style={{ ["--card" as string]: p.theme.bg, color: p.theme.ink }}>
                <BottleArt product={p} className="mini-bottle" />
                <h2>{p.name}</h2>
                <p>{p.tagline}</p>
                <strong>{formatMoney(p.price, p.currency)}</strong>
              </Link>
            ))}
          </div>
        </section>
      </main>
    </div>
  );
}
