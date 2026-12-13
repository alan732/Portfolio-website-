import { useEffect } from "react";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import HoverLinks from "./HoverLinks";
import { gsap } from "gsap";
import { ScrollSmoother } from "gsap/ScrollSmoother";
import { MdDownload } from "react-icons/md";
import "./styles/Navbar.css";

gsap.registerPlugin(ScrollSmoother, ScrollTrigger);
export let smoother: ScrollSmoother;

const Navbar = () => {
  useEffect(() => {
    const prefersReducedMotion = window.matchMedia(
      "(prefers-reduced-motion: reduce)"
    ).matches;
    smoother = ScrollSmoother.create({
      wrapper: "#smooth-wrapper",
      content: "#smooth-content",
      smooth: 1.0,
      speed: 1.2,
      // data-speed parallax effects; disabled for reduced-motion users
      effects: !prefersReducedMotion,
      autoResize: true,
      ignoreMobileResize: true,
    });

    smoother.scrollTop(0);
    smoother.paused(true);
    ScrollTrigger.refresh(true);

    let links = document.querySelectorAll(".header ul a");
    const clickHandlers: Array<{ el: HTMLAnchorElement; fn: (e: Event) => void }> = [];
    links.forEach((elem) => {
      let element = elem as HTMLAnchorElement;
      // Skip links without a data-href (e.g. the Resume download link)
      // so their default behaviour (file download) is preserved.
      if (!element.getAttribute("data-href")) return;
      const onClick = (e: Event) => {
        e.preventDefault();
        let targetEl = e.currentTarget as HTMLAnchorElement;
        let section = targetEl.getAttribute("data-href");
        if (!section) return;
        if (window.innerWidth > 1024) {
          smoother.scrollTo(section, true, "top top");
        } else {
          document.querySelector(section)?.scrollIntoView({ behavior: "smooth" });
        }
      };
      element.addEventListener("click", onClick);
      clickHandlers.push({ el: element, fn: onClick });
    });
    const onResize = () => {
      ScrollSmoother.refresh(true);
    };
    window.addEventListener("resize", onResize);
    return () => {
      window.removeEventListener("resize", onResize);
      clickHandlers.forEach(({ el, fn }) => el.removeEventListener("click", fn));
    };
  }, []);
  return (
    <>
      <div className="header">
        <a href="/#" className="navbar-title" data-cursor="disable">
          Alan.
        </a>
        <a
          href="mailto:adsouza978@gmail.com"
          className="navbar-connect"
          data-cursor="disable"
        >
          adsouza978@gmail.com
        </a>
        <ul>
          <li>
            <a data-href="#about" href="#about">
              <HoverLinks text="ABOUT" />
            </a>
          </li>
          <li>
            <a data-href="#work" href="#work">
              <HoverLinks text="WORK" />
            </a>
          </li>
          <li>
            <a data-href="#contact" href="#contact">
              <HoverLinks text="CONTACT" />
            </a>
          </li>
          <li>
            <a
              href="/Alan_Dsouza_Resume.pdf"
              download="Alan_Dsouza_Resume.pdf"
              className="navbar-download"
              data-cursor="disable"
              aria-label="Download Alan Dsouza's resume (PDF)"
            >
              <HoverLinks text="RESUME" />
              <MdDownload className="navbar-download-icon" />
            </a>
          </li>
        </ul>
      </div>

      <div className="landing-circle1"></div>
      <div className="landing-circle2"></div>
      <div className="nav-fade"></div>
    </>
  );
};

export default Navbar;
