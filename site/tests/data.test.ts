import fs from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";
import { percentOff, formatMoney } from "../lib/format";
import { isOfferActive, shouldShowOffer } from "../lib/offer";
import { loadOffer, loadProducts, parseProduct } from "../lib/products";
import { OfferSchema, type Offer } from "../lib/schema";

const offer: Offer = OfferSchema.parse({
  id: "x", headline: "h", start: "2026-12-01T00:00:00+05:30", end: "2026-12-31T23:59:59+05:30",
});

describe("products", () => {
  const products = loadProducts();

  it("renders two products from two JSON files with different slugs", () => {
    expect(products.length).toBeGreaterThanOrEqual(2);
    expect(new Set(products.map((p) => p.slug)).size).toBe(products.length);
  });

  it("matches the brief for the classic product", () => {
    const classic = products.find((p) => p.slug === "classic-cold-brew-6-pack")!;
    expect(classic.name).toBe("Daily Brew Classic Cold Brew");
    expect(classic.pack).toBe("200 ml × 6 pack");
    expect([classic.price, classic.mrp]).toEqual([540, 600]);
    expect(classic.benefits).toHaveLength(3);
    expect(classic.faqs).toHaveLength(4);
    expect(percentOff(classic.price, classic.mrp)).toBe(10);
  });

  it("rejects a file that breaks the schema, naming the file and the field", () => {
    const good = JSON.parse(fs.readFileSync(path.join("data", "products", "classic-cold-brew-6-pack.json"), "utf-8"));
    expect(() => parseProduct({ ...good, mrp: 100 }, "bad.json")).toThrow(/bad\.json[\s\S]*mrp/);
    expect(() => parseProduct({ ...good, benefits: good.benefits.slice(0, 2) }, "bad.json")).toThrow(/benefits/);
    expect(() => parseProduct({ ...good, theme: { ...good.theme, bg: "red" } }, "bad.json")).toThrow(/theme\.bg/);
  });

  it("keeps product copy out of the template (components hold no product strings)", () => {
    const sources = fs.readdirSync("components").map((f) => fs.readFileSync(path.join("components", f), "utf-8")).join("\n");
    for (const p of products) {
      for (const text of [p.name, p.tagline, p.pack, p.description]) expect(sources).not.toContain(text);
    }
  });

  it("every image a product points at exists in public/", () => {
    for (const p of products) if (p.image) expect(fs.existsSync(path.join("public", p.image))).toBe(true);
  });

  it("formats money in rupees", () => {
    expect(formatMoney(540, "INR")).toContain("540");
  });
});

describe("offer window", () => {
  it("is hidden before the start and visible from the exact start", () => {
    expect(isOfferActive(offer, new Date("2026-11-30T18:29:59Z"))).toBe(false); // 23:59:59 IST on 30 Nov
    expect(isOfferActive(offer, new Date("2026-11-30T18:30:00Z"))).toBe(true); // 00:00:00 IST on 1 Dec
  });

  it("is hidden from the exact end", () => {
    expect(isOfferActive(offer, new Date("2026-12-31T18:29:58Z"))).toBe(true);
    expect(isOfferActive(offer, new Date("2026-12-31T18:29:59Z"))).toBe(false);
    expect(isOfferActive(offer, new Date("2027-01-15T00:00:00Z"))).toBe(false);
  });

  it("honours appliesTo", () => {
    const scoped: Offer = { ...offer, appliesTo: ["classic-cold-brew-6-pack"] };
    const now = new Date("2026-12-13T00:00:00Z");
    expect(shouldShowOffer(scoped, "classic-cold-brew-6-pack", now)).toBe(true);
    expect(shouldShowOffer(scoped, "hazelnut-cold-brew-6-pack", now)).toBe(false);
  });

  it("rejects an offer whose end is before its start, and a date with no offset", () => {
    expect(() => OfferSchema.parse({ ...offer, start: offer.end, end: offer.start })).toThrow();
    expect(() => OfferSchema.parse({ ...offer, start: "2026-12-01T00:00:00" })).toThrow();
  });

  it("the shipped offer file is valid", () => {
    expect(loadOffer()?.code).toBe("BREW15");
  });
});
