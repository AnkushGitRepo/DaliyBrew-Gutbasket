"use client";

import { useEffect, useState } from "react";
import { shouldShowOffer } from "../lib/offer";
import type { Offer } from "../lib/schema";

/**
 * The date check runs in the browser, after mount. A static page built today would otherwise freeze "now" at build time
 * and keep showing (or hiding) the banner after its window changes. Before mount nothing is rendered.
 */
export function OfferBanner({ offer, slug }: { offer: Offer | null; slug: string }) {
  const [now, setNow] = useState<Date | null>(null);

  useEffect(() => {
    setNow(new Date());
    const timer = setInterval(() => setNow(new Date()), 60_000);
    return () => clearInterval(timer);
  }, []);

  if (!offer || !now || !shouldShowOffer(offer, slug, now)) return null;

  return (
    <div className="offer" role="region" aria-label="Current offer">
      <strong>{offer.headline}</strong>
      {offer.code ? <span className="offer-code">Code {offer.code}</span> : null}
      {offer.detail ? <span className="offer-detail">{offer.detail}</span> : null}
    </div>
  );
}
