import "./styles/Career.css";

const Career = () => {
  return (
    <div className="career-section section-container">
      <div className="career-container">
        <h2 data-parallax-layer="career-title" data-parallax-speed="-0.45">
          My career <span>&</span>
          <br /> experience
        </h2>
        <div className="career-info">
          <div className="career-timeline">
            <div className="career-dot"></div>
          </div>
          <div
            className="career-info-box"
            data-parallax-layer="career-card-1"
            data-parallax-speed="0.4"
          >
            <div className="career-info-in">
              <div className="career-role">
                <h4>E-Commerce Executive & Social Media Specialist</h4>
                <h5>Patterns LLC (Aug 2025 – Jan 2026)</h5>
              </div>
              <h3>2025</h3>
            </div>
            <p>
              Managed day-to-day e-commerce operations including product
              listings, online-store management, order processing, and customer
              support. Created platform-specific creative assets and conducted
              product, competitor, and market research.
            </p>
          </div>
          <div
            className="career-info-box"
            data-parallax-layer="career-card-2"
            data-parallax-speed="-0.3"
          >
            <div className="career-info-in">
              <div className="career-role">
                <h4>iGaming Marketing & Social Media Specialist</h4>
                <h5>Inferno Partners · Remote — UAE (Feb – Aug 2026)</h5>
              </div>
              <h3>2026</h3>
            </div>
            <p>
              Worked remotely with a UAE-based iGaming company, supporting
              content and marketing initiatives for international gaming and
              betting audiences. Researched gaming trends, audience behavior,
              and player engagement strategies.
            </p>
          </div>
          <div
            className="career-info-box"
            data-parallax-layer="career-card-3"
            data-parallax-speed="0.55"
          >
            <div className="career-info-in">
              <div className="career-role">
                <h4>Founder & Digital Marketing Strategist</h4>
                <h5>Sociallane · Self-Employed (Jan 2026 – Present)</h5>
              </div>
              <h3>NOW</h3>
            </div>
            <p>
              Founded and lead Sociallane, a digital marketing agency helping
              brands strengthen their online presence. Manage end-to-end agency
              operations, client acquisition, content systems, and campaigns
              across gaming/iGaming, e-commerce, fashion, and digital brands.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Career;
