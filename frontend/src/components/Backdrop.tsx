const WAVE = "M-20 880 C150 828 300 810 460 814 C700 820 850 893 1060 885 C1300 876 1500 818 1700 783";

/** Fixed, decorative background: soft colour pools; the home variant adds a dot grid, a glowing wave along the bottom. */
export default function Backdrop({ variant = "home" }: { variant?: "home" | "app" }) {
  return (
    <div className={`backdrop backdrop--${variant}`} aria-hidden="true">
      <div className="backdrop__pool backdrop__pool--violet" />
      <div className="backdrop__pool backdrop__pool--blue" />
      <div className="backdrop__pool backdrop__pool--amber" />
      {variant === "home" && (
        <>
          <div className="backdrop__dots" />
          <svg className="backdrop__art" viewBox="0 0 1672 941" preserveAspectRatio="xMidYMax slice">
            <defs>
              <linearGradient id="waveStroke" x1="0" y1="0" x2="1672" y2="0" gradientUnits="userSpaceOnUse">
                <stop offset="0" stopColor="#6c5ce7" stopOpacity="0.9" /><stop offset="0.3" stopColor="#3b6bf0" /><stop offset="0.55" stopColor="#0e9f76" />
                <stop offset="0.78" stopColor="#ee705c" /><stop offset="1" stopColor="#f2a24a" stopOpacity="0.5" />
              </linearGradient>
              <linearGradient id="waveFill" x1="0" y1="0" x2="1672" y2="0" gradientUnits="userSpaceOnUse">
                <stop offset="0" stopColor="#6c5ce7" stopOpacity="0.16" /><stop offset="0.5" stopColor="#0e9f76" stopOpacity="0.1" /><stop offset="1" stopColor="#ee705c" stopOpacity="0.1" />
              </linearGradient>
              <filter id="softGlow2" x="-10%" y="-40%" width="120%" height="180%"><feGaussianBlur stdDeviation="9" /></filter>
            </defs>
            <path d={`${WAVE} L1700 960 L-20 960 Z`} fill="url(#waveFill)" />
            <path d={WAVE} stroke="url(#waveStroke)" strokeWidth="14" fill="none" opacity="0.5" filter="url(#softGlow2)" />
            <path d={WAVE} stroke="url(#waveStroke)" strokeWidth="3" fill="none" />
          </svg>
        </>
      )}
    </div>
  );
}
