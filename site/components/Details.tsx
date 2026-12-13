import type { Product } from "../lib/schema";

export function Details({ product }: { product: Product }) {
  return (
    <section className="section split" aria-label="Ingredients and how to serve">
      <div data-reveal>
        <h2>What is inside</h2>
        <ul className="ingredients">
          {product.ingredients.map((i) => (
            <li key={i.name}><strong>{i.name}</strong><span>{i.note}</span></li>
          ))}
        </ul>
        <p className="storage">{product.storage}</p>
      </div>
      <div data-reveal>
        <h2>How to serve</h2>
        <ol className="steps">
          {product.serve.map((s) => (
            <li key={s.title}><strong>{s.title}</strong><span>{s.body}</span></li>
          ))}
        </ol>
      </div>
    </section>
  );
}
