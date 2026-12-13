import { PropsWithChildren } from "react";
import "./styles/Landing.css";
import DownloadResume from "./DownloadResume";

const Landing = ({ children }: PropsWithChildren) => {
  return (
    <>
      <div className="landing-section" id="landingDiv">
        <div className="landing-container">
          <div
            className="landing-intro-wrap"
            data-parallax-layer="landing-intro"
            data-parallax-speed="-0.6"
          >
            <div className="landing-intro">
              <h2>Hello! I'm</h2>
              <h1>
                ALAN
                <br />
                <span>DSOUZA</span>
              </h1>
            </div>
          </div>
          <div
            className="landing-info-wrap"
            data-parallax-layer="landing-info"
            data-parallax-speed="0.75"
          >
            <div className="landing-info">
              <h3>A Strategic</h3>
              <h2 className="landing-info-h2">
                <div className="landing-h2-1">Social</div>
                <div className="landing-h2-2">Digital</div>
              </h2>
              <h2>
                <div className="landing-h2-info">Marketer</div>
                <div className="landing-h2-info-1">Strategist</div>
              </h2>
              <div className="landing-resume">
                <DownloadResume />
              </div>
            </div>
          </div>
        </div>
        {children}
      </div>
    </>
  );
};

export default Landing;
