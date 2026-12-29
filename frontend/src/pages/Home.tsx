import Backdrop from "../components/Backdrop";
import FeatureCard from "../components/FeatureCard";
import Header from "../components/Header";
import { FEATURES } from "../config/features";

export default function Home() {
  return (
    <div className="page">
      <Backdrop />
      <Header />
      <main className="hero hero--home">
        <p className="eyebrow"><span>Shared Expense Discovery</span></p>
        <h1 className="hero__title">
          Turn Shared Expense Feedback{" "}<br />
          into <span className="gradient-text">Settle Up Insights</span>
        </h1>
        <p className="hero__lead">
          Explore real experiences of splitting and settling, uncover why some balances clear in days while others stay open, and identify opportunities to get more expenses settled within 7 days.
        </p>
        <nav className="cards" aria-label="Main sections">
          {FEATURES.map((f) => <FeatureCard key={f.key} feature={f} />)}
        </nav>
      </main>
    </div>
  );
}
