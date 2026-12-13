import { MdDownload } from "react-icons/md";
import "./styles/DownloadResume.css";

interface Props {
  small?: boolean;
}

const DownloadResume = ({ small = false }: Props) => {
  return (
    <a
      href="/Alan_Dsouza_Resume.pdf"
      download="Alan_Dsouza_Resume.pdf"
      className={`download-resume-btn${small ? " download-resume-btn--sm" : ""}`}
      data-cursor="disable"
      aria-label="Download Alan Dsouza's resume (PDF)"
    >
      <MdDownload />
      <span>Download Resume</span>
    </a>
  );
};

export default DownloadResume;
