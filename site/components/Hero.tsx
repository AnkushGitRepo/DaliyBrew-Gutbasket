import { formatMoney, percentOff } from "../lib/format";
import type { Product } from "../lib/schema";
import { BottleArt } from "./BottleArt";

export function Hero({ product }: { product: Product }) {
  const off = percentOff(product.price, product.mrp);
  return (
    <section className="hero" data-hero>
      <div className="hero-copy">
        <p className="eyebrow">{product.pack}</p>
        <h1>{product.name}</h1>
        <p className="lede">{product.tagline}</p>
        <p className="price" aria-label="Price">
          <strong>{formatMoney(product.price, product.currency)}</strong>
          {off > 0 ? (
            <>
              <s>{formatMoney(product.mrp, product.currency)}</s>
              <span className="badge">{off}% off</span>
            </>
          ) : null}
        </p>
        <p className="desc">{product.description}</p>
      </div>
      <div className="hero-art" aria-hidden="false">
        <div className="ring" />
        <BottleArt product={product} className="bottle" />
      </div>
    </section>
  );
}
