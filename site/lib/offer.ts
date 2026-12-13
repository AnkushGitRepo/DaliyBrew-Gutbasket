import type { Offer } from "./schema";

/** Pure: `now` is passed in so the window can be tested and is never frozen at build time. */
export function isOfferActive(offer: Offer, now: Date): boolean {
  const t = now.getTime();
  return Date.parse(offer.start) <= t && t < Date.parse(offer.end);
}

export function offerAppliesTo(offer: Offer, slug: string): boolean {
  return !offer.appliesTo || offer.appliesTo.includes(slug);
}

export function shouldShowOffer(offer: Offer, slug: string, now: Date): boolean {
  return offerAppliesTo(offer, slug) && isOfferActive(offer, now);
}
