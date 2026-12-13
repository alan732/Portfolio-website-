import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

gsap.registerPlugin(ScrollTrigger);

export function initParallax(): () => void {
  if (
    typeof window !== "undefined" &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches
  ) {
    return () => {};
  }

  const mm = gsap.matchMedia();

  const buildLayerTweens = (amplitude: number) => {
    const layers = Array.from(
      document.querySelectorAll<HTMLElement>("[data-parallax-layer]")
    );

    layers.forEach((el) => {
      // Never apply vertical parallax to the pinned Work section itself.
      if (el.id === "work" || el.classList.contains("work-section")) return;

      const rawSpeed = parseFloat(el.dataset.parallaxSpeed ?? "0.3");
      const speed = Number.isFinite(rawSpeed) ? rawSpeed : 0.3;
      const distance = Math.round(speed * amplitude);
      if (distance === 0) return;

      const isBackdropOrHero =
        el.closest(".parallax-backdrop") !== null ||
        el.closest(".landing-section") !== null;

      const triggerEl = isBackdropOrHero
        ? document.querySelector<HTMLElement>("#smooth-content") || el
        : el.closest<HTMLElement>(
            ".about-section, .whatIDO, .career-section, .work-section, .techstack, .contact-section"
          ) || el;

      gsap.fromTo(
        el,
        { y: 0 },
        {
          y: distance,
          ease: "none",
          scrollTrigger: {
            trigger: triggerEl,
            start: isBackdropOrHero ? "top top" : "top bottom",
            end: "bottom top",
            scrub: true,
            invalidateOnRefresh: true,
          },
        }
      );
    });
  };

  mm.add("(min-width: 1025px)", () => {
    buildLayerTweens(180);
  });

  mm.add("(max-width: 1024px)", () => {
    buildLayerTweens(80);
  });

  return () => {
    mm.revert();
  };
}
