import { starString } from "../lib/format";
import type { Product } from "../lib/schema";

export function Reviews({ reviews }: { reviews: Product["reviews"] }) {
  return (
    <section className="section" aria-labelledby="reviews-h">
      <div className="reviews-head" data-reveal>
        <h2 id="reviews-h">What people say</h2>
        <p className="rating"><strong>{reviews.rating.toFixed(1)}</strong> <span aria-hidden="true">{starString(reviews.rating)}</span> <small>({reviews.count} reviews)</small></p>
      </div>
      <div className="cards" data-stagger>
        {reviews.items.map((r) => (
          <figure className="card review" key={r.name + r.title}>
            <p className="stars" aria-label={`${r.rating} out of 5`}>{starString(r.rating)}</p>
            <blockquote><strong>{r.title}</strong><br />{r.body}</blockquote>
            <figcaption>{r.name}, {r.city}</figcaption>
          </figure>
        ))}
      </div>
      <p className="fineprint">{reviews.note}</p>
    </section>
  );
}
