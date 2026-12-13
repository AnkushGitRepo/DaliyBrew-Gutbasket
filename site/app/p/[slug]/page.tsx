import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { Benefits } from "../../../components/Benefits";
import { BuyBar } from "../../../components/BuyBar";
import { Details } from "../../../components/Details";
import { Faq } from "../../../components/Faq";
import { Hero } from "../../../components/Hero";
import { Marquee } from "../../../components/Marquee";
import { Motion } from "../../../components/Motion";
import { OfferBanner } from "../../../components/OfferBanner";
import { Reviews } from "../../../components/Reviews";
import { SiteHeader } from "../../../components/SiteHeader";
import { loadOffer, loadProduct, loadProducts } from "../../../lib/products";

type Props = { params: Promise<{ slug: string }> };

export function generateStaticParams() {
  return loadProducts().map((p) => ({ slug: p.slug }));
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const product = loadProduct((await params).slug);
  return product ? { title: `${product.name} | Daily Brew`, description: product.description } : {};
}

export default async function ProductPage({ params }: Props) {
  const { slug } = await params;
  const product = loadProduct(slug);
  if (!product) notFound();
  const offer = loadOffer();
  const { bg, ink, accent, card } = product.theme;

  return (
    <div className="page" style={{ ["--bg" as string]: bg, ["--ink" as string]: ink, ["--accent" as string]: accent, ["--card" as string]: card }}>
      <OfferBanner offer={offer} slug={product.slug} />
      <SiteHeader products={loadProducts()} current={product.slug} />
      <Motion>
        <main>
          <Hero product={product} />
          <Marquee items={product.marquee} />
          <Benefits items={product.benefits} />
          <Details product={product} />
          <Reviews reviews={product.reviews} />
          <Faq items={product.faqs} />
          <p className="fineprint health">{product.healthNote}</p>
        </main>
      </Motion>
      <BuyBar product={product} />
    </div>
  );
}
