import {
  FaInstagram,
  FaLinkedinIn,
} from "react-icons/fa6";
import "./styles/SocialIcons.css";
import { TbNotes } from "react-icons/tb";
import { useEffect } from "react";
import HoverLinks from "./HoverLinks";

const SocialIcons = () => {
  useEffect(() => {
    const social = document.getElementById("social");
    if (!social) return;

    const mediaQuery = window.matchMedia("(min-width: 900px)");
    const cleanups: Array<() => void> = [];

    const stopEffects = () => {
      while (cleanups.length > 0) {
        const cleanup = cleanups.pop();
        cleanup?.();
      }
    };

    const startEffects = () => {
      stopEffects();
      if (!mediaQuery.matches) return;

      social.querySelectorAll("span").forEach((item) => {
        const elem = item as HTMLElement;
        const link = elem.querySelector("a");
        if (!link) return;

        const initialRect = elem.getBoundingClientRect();
        let mouseX = initialRect.width / 2;
        let mouseY = initialRect.height / 2;
        let currentX = mouseX;
        let currentY = mouseY;
        let rafId = 0;
        let active = true;

        const updatePosition = () => {
          if (!active) return;
          currentX += (mouseX - currentX) * 0.1;
          currentY += (mouseY - currentY) * 0.1;

          link.style.setProperty("--siLeft", `${currentX}px`);
          link.style.setProperty("--siTop", `${currentY}px`);

          rafId = requestAnimationFrame(updatePosition);
        };

        const onMouseMove = (e: MouseEvent) => {
          const rect = elem.getBoundingClientRect();
          const x = e.clientX - rect.left;
          const y = e.clientY - rect.top;

          if (x < 40 && x > 10 && y < 40 && y > 5) {
            mouseX = x;
            mouseY = y;
          } else {
            mouseX = rect.width / 2;
            mouseY = rect.height / 2;
          }
        };

        document.addEventListener("mousemove", onMouseMove, { passive: true });
        rafId = requestAnimationFrame(updatePosition);

        cleanups.push(() => {
          active = false;
          cancelAnimationFrame(rafId);
          document.removeEventListener("mousemove", onMouseMove);
        });
      });
    };

    startEffects();
    const onMediaChange = () => startEffects();
    mediaQuery.addEventListener("change", onMediaChange);

    return () => {
      mediaQuery.removeEventListener("change", onMediaChange);
      stopEffects();
    };
  }, []);

  return (
    <div className="icons-section">
      <div className="social-icons" data-cursor="icons" id="social">
        <span>
          <a
            href="https://www.linkedin.com/in/alan-dsouza-554146282"
            target="_blank"
            rel="noopener noreferrer"
          >
            <FaLinkedinIn />
          </a>
        </span>
        <span>
          <a
            href="https://www.instagram.com"
            target="_blank"
            rel="noopener noreferrer"
          >
            <FaInstagram />
          </a>
        </span>
      </div>
      <a
        className="resume-button"
        href="/Alan_Dsouza_Resume.pdf"
        download="Alan_Dsouza_Resume.pdf"
        data-cursor="disable"
        aria-label="Download Alan Dsouza Resume PDF"
      >
        <HoverLinks text="RESUME" />
        <span>
          <TbNotes />
        </span>
      </a>
    </div>
  );
};

export default SocialIcons;
