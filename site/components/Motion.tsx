"use client";

import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { useEffect, useRef, type ReactNode } from "react";

/** Scroll animation for any child marked data-reveal / data-stagger / data-float. Skipped entirely for reduced motion. */
export function Motion({ children }: { children: ReactNode }) {
  const root = useRef<HTMLDivElement>(null);

  useEffect(() => {
    gsap.registerPlugin(ScrollTrigger);
    const media = gsap.matchMedia();
    media.add("(prefers-reduced-motion: no-preference)", () => {
      const scope = root.current;
      if (!scope) return;
      gsap.utils.toArray<HTMLElement>("[data-reveal]", scope).forEach((el) => {
        gsap.from(el, { y: 48, opacity: 0, duration: 0.9, ease: "power3.out", scrollTrigger: { trigger: el, start: "top 88%" } });
      });
      gsap.utils.toArray<HTMLElement>("[data-stagger]", scope).forEach((group) => {
        gsap.from(group.children, {
          y: 56, opacity: 0, duration: 0.8, stagger: 0.14, ease: "power3.out",
          scrollTrigger: { trigger: group, start: "top 85%" },
        });
      });
      const art = scope.querySelector("[data-float]");
      if (art) {
        gsap.to(art, { y: -14, rotate: 2, duration: 2.4, yoyo: true, repeat: -1, ease: "sine.inOut" });
        gsap.to(art, { scale: 1.12, scrollTrigger: { trigger: "[data-hero]", start: "top top", end: "bottom top", scrub: true } });
      }
    });
    return () => media.revert();
  }, []);

  return <div ref={root}>{children}</div>;
}
