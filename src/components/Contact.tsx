import { MdArrowOutward, MdCopyright } from "react-icons/md";
import "./styles/Contact.css";
import DownloadResume from "./DownloadResume";

const Contact = () => {
  return (
    <div className="contact-section section-container" id="contact">
      <div className="contact-container">
        <h3 data-parallax-layer="contact-title" data-parallax-speed="-0.4">
          Contact
        </h3>
        <div className="contact-flex">
          <div
            className="contact-box"
            data-parallax-layer="contact-col-1"
            data-parallax-speed="0.15"
          >
            <h4>Email</h4>
            <p>
              <a href="mailto:adsouza978@gmail.com" data-cursor="disable">
                adsouza978@gmail.com
              </a>
            </p>
            <h4>Phone</h4>
            <p>
              <a href="tel:+919664767599" data-cursor="disable">
                +91 9664767599
              </a>
            </p>
            <h4>Resume</h4>
            <p>
              <DownloadResume small />
            </p>
          </div>
          <div
            className="contact-box"
            data-parallax-layer="contact-col-2"
            data-parallax-speed="0.28"
          >
            <h4>Social</h4>
            <a
              href="https://www.linkedin.com/in/alan-dsouza-554146282"
              target="_blank"
              data-cursor="disable"
              className="contact-social"
            >
              LinkedIn <MdArrowOutward />
            </a>
            <a
              href="https://www.instagram.com"
              target="_blank"
              data-cursor="disable"
              className="contact-social"
            >
              Instagram <MdArrowOutward />
            </a>
          </div>
          <div
            className="contact-box"
            data-parallax-layer="contact-col-3"
            data-parallax-speed="0.42"
          >
            <h2>
              Vadodara, Gujarat, India <br /> <span>Open to Global Remote</span>
            </h2>
            <h5>
              <MdCopyright /> 2026 Alan Dsouza
            </h5>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Contact;
