import "./styles/Work.css";
import WorkImage from "./WorkImage";
import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { useGSAP } from "@gsap/react";

gsap.registerPlugin(useGSAP, ScrollTrigger);

const projects = [
  {
    title: "International Client Growth",
    category: "Social Media Management",
    tools: "Meta Business Suite, Hootsuite, Buffer, Analytics",
    image: "/images/work-1.jpg",
  },
  {
    title: "E-Commerce Digital Strategy",
    category: "DTC & Store Optimization",
    tools: "Shopify, Product Research, Competitor Analysis",
    image: "/images/work-2.svg",
  },
  {
    title: "Interactive Marketing Assets",
    category: "3D & Visual Storytelling",
    tools: "Canva, Figma, CapCut, 3D Digital Experiences",
    image: "/images/work-3.svg",
  },
  {
    title: "Sociallane Agency",
    category: "Digital Marketing Agency",
    tools: "Instagram, LinkedIn, Facebook, X, Notion",
    image: "/images/work-4.jpg",
  },
  {
    title: "iGaming Audience Growth",
    category: "UAE Remote Campaign",
    tools: "Community Management, Trend Analysis, Acquisition",
    image: "/images/work-5.svg",
  },
  {
    title: "Patterns LLC E-Commerce",
    category: "Operations & Social Growth",
    tools: "Store Management, Copywriting, Market Research",
    image: "/images/work-6.svg",
  },
];

const Work = () => {
  useGSAP(() => {
    const mm = gsap.matchMedia();

    mm.add("(min-width: 768px)", () => {
      let translateX: number = 0;

      function setTranslateX() {
        const box = document.getElementsByClassName("work-box");
        const container = document.querySelector(".work-container");
        if (!box.length || !container || !box[0].parentElement) return;
        const rectLeft = container.getBoundingClientRect().left;
        const rect = box[0].getBoundingClientRect();
        const parentWidth = box[0].parentElement.getBoundingClientRect().width;
        const padding: number =
          parseInt(window.getComputedStyle(box[0]).padding) / 2 || 0;
        translateX = Math.max(
          0,
          rect.width * box.length - (rectLeft + parentWidth) + padding
        );
      }

      setTranslateX();

      const timeline = gsap.timeline({
        scrollTrigger: {
          trigger: ".work-section",
          start: "top top",
          end: () => {
            setTranslateX();
            return `+=${translateX}`;
          },
          scrub: true,
          pin: true,
          pinSpacing: true,
          invalidateOnRefresh: true,
          id: "work",
        },
      });

      timeline.to(".work-flex", {
        x: () => -translateX,
        ease: "none",
      });

      const refreshId = requestAnimationFrame(() => {
        ScrollTrigger.refresh();
      });

      return () => {
        cancelAnimationFrame(refreshId);
        timeline.kill();
        ScrollTrigger.getById("work")?.kill();
      };
    });

    return () => {
      mm.revert();
    };
  }, []);
  return (
    <div className="work-section" id="work">
      <div
        className="work-parallax-bg"
        data-parallax-layer="work-bg"
        data-parallax-speed="-0.4"
        aria-hidden="true"
      />
      <div className="work-container section-container">
        <h2 data-parallax-layer="work-title" data-parallax-speed="-0.3">
          My <span>Work</span>
        </h2>
        <div className="work-flex">
          {projects.map((project, index) => (
            <div className="work-box" key={index}>
              <div className="work-info">
                <div className="work-title">
                  <h3>0{index + 1}</h3>

                  <div>
                    <h4>{project.title}</h4>
                    <p>{project.category}</p>
                  </div>
                </div>
                <h4>Tools and features</h4>
                <p>{project.tools}</p>
              </div>
              <WorkImage image={project.image} alt={project.title} />
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

export default Work;
