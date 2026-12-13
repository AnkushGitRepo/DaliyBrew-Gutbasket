import type { Product } from "../lib/schema";

export function Benefits({ items }: { items: Product["benefits"] }) {
  return (
    <section className="section" aria-labelledby="benefits-h">
      <h2 id="benefits-h" data-reveal>Why you will like it</h2>
      <div className="cards" data-stagger>
        {items.map((b, i) => (
          <article className="card" key={b.title}>
            <span className="num">0{i + 1}</span>
            {b.stat ? <p className="stat">{b.stat}</p> : null}
            <h3>{b.title}</h3>
            <p>{b.body}</p>
          </article>
        ))}
      </div>
    </section>
  );
}
