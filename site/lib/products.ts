import fs from "node:fs";
import path from "node:path";
import { OfferSchema, ProductSchema, type Offer, type Product } from "./schema";

const DATA = path.join(process.cwd(), "data");

function readJson(file: string): unknown {
  return JSON.parse(fs.readFileSync(file, "utf-8"));
}

/** Loads and validates one file; throws with the file name and the first problems so a bad file fails the build loudly. */
export function parseProduct(raw: unknown, file: string): Product {
  const result = ProductSchema.safeParse(raw);
  if (!result.success) {
    const problems = result.error.issues.slice(0, 5).map((i) => `${i.path.join(".") || "(root)"}: ${i.message}`);
    throw new Error(`Invalid product file ${file}:\n  ${problems.join("\n  ")}`);
  }
  return result.data;
}

export function loadProducts(dir: string = path.join(DATA, "products")): Product[] {
  const products = fs
    .readdirSync(dir)
    .filter((f) => f.endsWith(".json"))
    .sort()
    .map((f) => parseProduct(readJson(path.join(dir, f)), f));
  const slugs = new Set(products.map((p) => p.slug));
  if (slugs.size !== products.length) throw new Error("Duplicate product slug in data/products");
  return products;
}

export function loadProduct(slug: string): Product | undefined {
  return loadProducts().find((p) => p.slug === slug);
}

export function loadOffer(file: string = path.join(DATA, "offer.json")): Offer | null {
  if (!fs.existsSync(file)) return null;
  const result = OfferSchema.safeParse(readJson(file));
  if (!result.success) {
    throw new Error(`Invalid offer file: ${result.error.issues.map((i) => `${i.path.join(".")}: ${i.message}`).join("; ")}`);
  }
  return result.data;
}
