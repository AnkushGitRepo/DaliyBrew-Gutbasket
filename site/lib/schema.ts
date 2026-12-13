import { z } from "zod";

const hex = z.string().regex(/^#[0-9a-fA-F]{6}$/, "must be a #rrggbb colour");
const text = z.string().trim().min(1);

export const ProductSchema = z
  .object({
    slug: z.string().regex(/^[a-z0-9]+(-[a-z0-9]+)*$/, "lowercase letters, digits and dashes"),
    name: text,
    tagline: text,
    description: text,
    pack: text,
    price: z.number().positive(),
    mrp: z.number().positive(),
    currency: z.string().length(3),
    theme: z.object({ bg: hex, ink: hex, accent: hex, card: hex }),
    marquee: z.array(text).min(2),
    benefits: z.array(z.object({ title: text, body: text, stat: text.optional() })).length(3),
    ingredients: z.array(z.object({ name: text, note: text })).min(2),
    storage: text,
    serve: z.array(z.object({ title: text, body: text })).min(2),
    faqs: z.array(z.object({ q: text, a: text })).length(4),
    reviews: z.object({
      rating: z.number().min(0).max(5),
      count: z.number().int().nonnegative(),
      note: text,
      items: z
        .array(z.object({ name: text, city: text, rating: z.number().int().min(1).max(5), title: text, body: text }))
        .min(1),
    }),
    healthNote: text,
    image: z.string().startsWith("/").optional(),
  })
  .refine((p) => p.mrp >= p.price, { message: "mrp must be at least price", path: ["mrp"] });

export const OfferSchema = z
  .object({
    id: text,
    headline: text,
    code: text.optional(),
    detail: text.optional(),
    start: z.iso.datetime({ offset: true }),
    end: z.iso.datetime({ offset: true }),
    appliesTo: z.array(z.string()).optional(),
  })
  .refine((o) => Date.parse(o.start) < Date.parse(o.end), { message: "start must be before end", path: ["end"] });

export type Product = z.infer<typeof ProductSchema>;
export type Offer = z.infer<typeof OfferSchema>;
