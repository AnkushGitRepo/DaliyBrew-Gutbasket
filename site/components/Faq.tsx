import type { Product } from "../lib/schema";

export function Faq({ items }: { items: Product["faqs"] }) {
  return (
    <section className="section" aria-labelledby="faq-h">
      <h2 id="faq-h" data-reveal>Questions</h2>
      <div className="faq" data-reveal>
        {items.map((f) => (
          <details key={f.q}>
            <summary>{f.q}</summary>
            <p>{f.a}</p>
          </details>
        ))}
      </div>
    </section>
  );
}
