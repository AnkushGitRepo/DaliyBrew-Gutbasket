"use client";

import { useState } from "react";
import { formatMoney } from "../lib/format";
import type { Product } from "../lib/schema";

/** Demo only: there is no cart behind this button. */
export function BuyBar({ product }: { product: Product }) {
  const [added, setAdded] = useState(false);
  return (
    <div className="buybar">
      <div>
        <strong>{formatMoney(product.price, product.currency)}</strong>
        <s>{formatMoney(product.mrp, product.currency)}</s>
        <small>{product.pack}</small>
      </div>
      <button type="button" onClick={() => setAdded(true)} aria-live="polite">
        {added ? "Added (demo)" : "Add to cart"}
      </button>
    </div>
  );
}
