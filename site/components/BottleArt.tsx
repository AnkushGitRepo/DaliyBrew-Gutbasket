import type { Product } from "../lib/schema";

/** Original vector bottle, coloured from the product theme. Used until a real photo is set in the product's `image` field. */
export function BottleArt({ product, className }: { product: Product; className?: string }) {
  if (product.image) {
    // eslint-disable-next-line @next/next/no-img-element
    return <img className={`${className ?? ""} photo`} src={product.image} alt={product.name} width={864} height={1152} />;
  }
  const { accent, ink, card } = product.theme;
  return (
    <svg className={className} viewBox="0 0 220 360" role="img" aria-label={`${product.name} bottle illustration`}>
      <ellipse cx="110" cy="342" rx="78" ry="12" fill="#000" opacity="0.28" />
      <rect x="86" y="14" width="48" height="34" rx="8" fill={ink} />
      <path d="M92 48h36v34c0 14 38 22 38 62v168a22 22 0 0 1-22 22H76a22 22 0 0 1-22-22V144c0-40 38-48 38-62z" fill={card} stroke={ink} strokeWidth="4" />
      <path d="M58 168h104v152a14 14 0 0 1-14 14H72a14 14 0 0 1-14-14z" fill={accent} />
      <rect x="70" y="204" width="80" height="84" rx="10" fill={ink} opacity="0.92" />
      <circle cx="110" cy="232" r="14" fill={accent} />
      <rect x="84" y="258" width="52" height="6" rx="3" fill={card} />
      <rect x="92" y="270" width="36" height="6" rx="3" fill={card} opacity="0.7" />
      <path d="M72 120c8-6 20-8 28-6" stroke={ink} strokeWidth="4" strokeLinecap="round" opacity="0.35" fill="none" />
    </svg>
  );
}
