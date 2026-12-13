import { lazy, PropsWithChildren, Suspense, useEffect, useState } from "react";
import About from "./About";
import Career from "./Career";
import Contact from "./Contact";
import Cursor from "./Cursor";
import Landing from "./Landing";
import Navbar from "./Navbar";
import SocialIcons from "./SocialIcons";
import WhatIDo from "./WhatIDo";
import Work from "./Work";
import setSplitText from "./utils/splitText";
import { initParallax } from "./utils/parallax";
import "./styles/Parallax.css";

const TechStack = lazy(() => import("./TechStack"));

const MainContainer = ({ children }: PropsWithChildren) => {
  const [isDesktopView, setIsDesktopView] = useState<boolean>(
    window.innerWidth > 1024
  );

  useEffect(() => {
    const resizeHandler = () => {
      setSplitText();
      setIsDesktopView(window.innerWidth > 1024);
    };
    resizeHandler();
    window.addEventListener("resize", resizeHandler);
    return () => {
      window.removeEventListener("resize", resizeHandler);
    };
  }, [isDesktopView]);

  useEffect(() => {
    const cleanupParallax = initParallax();
    return () => {
      cleanupParallax();
    };
  }, [isDesktopView]);

  return (
    <div className="container-main">
      <Cursor />
      <Navbar />
      <SocialIcons />
      {isDesktopView && children}
      <div id="smooth-wrapper">
        <div id="smooth-content">
          <div className="container-main">
            <div className="parallax-backdrop" aria-hidden="true">
              <div
                className="parallax-grid"
                data-parallax-layer="backdrop-grid"
                data-parallax-speed="-0.35"
              />
              <div
                className="parallax-orb parallax-orb--1"
                data-parallax-layer="backdrop-orb-1"
                data-parallax-speed="-0.55"
              />
              <div
                className="parallax-orb parallax-orb--2"
                data-parallax-layer="backdrop-orb-2"
                data-parallax-speed="0.45"
              />
              <div
                className="parallax-orb parallax-orb--3"
                data-parallax-layer="backdrop-orb-3"
                data-parallax-speed="-0.75"
              />
            </div>
            <Landing>{!isDesktopView && children}</Landing>
            <About />
            <WhatIDo />
            <Career />
            <Work />
            {isDesktopView && (
              <Suspense fallback={<div>Loading....</div>}>
                <TechStack />
              </Suspense>
            )}
            <Contact />
          </div>
        </div>
      </div>
    </div>
  );
};

export default MainContainer;
