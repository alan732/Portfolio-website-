import { useEffect, useRef } from "react";
import "./styles/WhatIDo.css";
import { ScrollTrigger } from "gsap/ScrollTrigger";

const WhatIDo = () => {
  const containerRef = useRef<(HTMLDivElement | null)[]>([]);
  const setRef = (el: HTMLDivElement | null, index: number) => {
    containerRef.current[index] = el;
  };
  useEffect(() => {
    if (ScrollTrigger.isTouch) {
      containerRef.current.forEach((container) => {
        if (container) {
          container.classList.remove("what-noTouch");
          container.addEventListener("click", () => handleClick(container));
        }
      });
    }
    return () => {
      containerRef.current.forEach((container) => {
        if (container) {
          container.removeEventListener("click", () => handleClick(container));
        }
      });
    };
  }, []);
  return (
    <div className="whatIDO">
      <div
        className="what-box"
        data-parallax-layer="whatido-title"
        data-parallax-speed="-0.55"
      >
        <h2 className="title">
          W<span className="hat-h2">HAT</span>
          <div>
            I<span className="do-h2"> DO</span>
          </div>
        </h2>
      </div>
      <div
        className="what-box"
        data-parallax-layer="whatido-cards"
        data-parallax-speed="0.5"
      >
        <div className="what-box-in">
          <div className="what-border2">
            <svg width="100%">
              <line
                x1="0"
                y1="0"
                x2="0"
                y2="100%"
                stroke="white"
                strokeWidth="2"
                strokeDasharray="7,7"
              />
              <line
                x1="100%"
                y1="0"
                x2="100%"
                y2="100%"
                stroke="white"
                strokeWidth="2"
                strokeDasharray="7,7"
              />
            </svg>
          </div>
          <div
            className="what-content what-noTouch"
            ref={(el) => setRef(el, 0)}
          >
            <div className="what-border1">
              <svg height="100%">
                <line
                  x1="0"
                  y1="0"
                  x2="100%"
                  y2="0"
                  stroke="white"
                  strokeWidth="2"
                  strokeDasharray="6,6"
                />
                <line
                  x1="0"
                  y1="100%"
                  x2="100%"
                  y2="100%"
                  stroke="white"
                  strokeWidth="2"
                  strokeDasharray="6,6"
                />
              </svg>
            </div>
            <div className="what-corner"></div>

            <div className="what-content-in">
              <h3>STRATEGY</h3>
              <h4>Organic Growth & Marketing</h4>
              <p>
                Elevating brand presence and driving measurable ROI through
                organic audience growth, content strategy, and algorithm
                optimization across global markets.
              </p>
              <h5>Skillset & tools</h5>
              <div className="what-content-flex">
                <div className="what-tags">Social Media Strategy</div>
                <div className="what-tags">Organic Growth</div>
                <div className="what-tags">Content Ideation</div>
                <div className="what-tags">Copywriting</div>
                <div className="what-tags">Brand Positioning</div>
                <div className="what-tags">Viral Trend Analysis</div>
                <div className="what-tags">Performance Tracking</div>
                <div className="what-tags">E-commerce Marketing</div>
                <div className="what-tags">Algorithm Optimization</div>
                <div className="what-tags">Competitor Research</div>
              </div>
              <div className="what-arrow"></div>
            </div>
          </div>
          <div
            className="what-content what-noTouch"
            ref={(el) => setRef(el, 1)}
          >
            <div className="what-border1">
              <svg height="100%">
                <line
                  x1="0"
                  y1="100%"
                  x2="100%"
                  y2="100%"
                  stroke="white"
                  strokeWidth="2"
                  strokeDasharray="6,6"
                />
              </svg>
            </div>
            <div className="what-corner"></div>
            <div className="what-content-in">
              <h3>PLATFORMS</h3>
              <h4>Creative & Analytics Tools</h4>
              <p>
                Building platform-specific campaigns, creative assets, and
                e-commerce workflows across Instagram, LinkedIn, Facebook, and
                X.
              </p>
              <h5>Skillset & tools</h5>
              <div className="what-content-flex">
                <div className="what-tags">Meta Business Suite</div>
                <div className="what-tags">Hootsuite</div>
                <div className="what-tags">Buffer</div>
                <div className="what-tags">Canva</div>
                <div className="what-tags">Figma</div>
                <div className="what-tags">CapCut</div>
                <div className="what-tags">Google Analytics</div>
                <div className="what-tags">Shopify</div>
                <div className="what-tags">Notion</div>
                <div className="what-tags">Slack</div>
              </div>
              <div className="what-arrow"></div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default WhatIDo;

function handleClick(container: HTMLDivElement) {
  container.classList.toggle("what-content-active");
  container.classList.remove("what-sibling");
  if (container.parentElement) {
    const siblings = Array.from(container.parentElement.children);

    siblings.forEach((sibling) => {
      if (sibling !== container) {
        sibling.classList.remove("what-content-active");
        sibling.classList.toggle("what-sibling");
      }
    });
  }
}
