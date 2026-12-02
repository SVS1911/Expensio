import { Link } from "react-router-dom";
import { HeaderThemeToggle } from "./components/ThemeToggle.jsx";

const highlights = [
  { icon: "▥", title: "Track expenses", description: "Log everyday spending and keep every purchase in one clear place." },
  { icon: "◎", title: "Set budgets", description: "Choose a comfortable spending limit and watch your choices add up." },
  { icon: "✳", title: "Reach goals", description: "Build mindful money habits and make room for what matters." }
];

const steps = [
  { number: "01", title: "Add what you spend", description: "Record an expense with its amount, category, date, and an optional note." },
  { number: "02", title: "Make a plan", description: "Set spending limits for everyday life or a trip, then keep an eye on progress." },
  { number: "03", title: "See the bigger picture", description: "Review recent activity and make thoughtful choices with a clear view of your money." }
];

export default function LandingPage({ authenticated }) {
  const startPath = authenticated ? "/dashboard" : "/register";
  const startLabel = authenticated ? "Open your dashboard" : "Start tracking free";

  return (
    <main className="public-landing">
      <header className="public-header">
        <Link className="public-brand" to="/" aria-label="Expensio home"><span aria-hidden="true">●</span> Expensio</Link>
        <nav className="public-nav" aria-label="Page sections">
          <a className="public-home-link active" href="#home" aria-current="page">Home</a>
          <a href="#features">Features</a>
          <a href="#how-it-works">How it works</a>
          <a href="#about">About</a>
        </nav>
        <div className="public-header-actions">
          <HeaderThemeToggle />
          {authenticated ? <Link className="public-login-link" to="/dashboard">Dashboard</Link> : <Link className="public-login-link" to="/login">Log in</Link>}
          <Link className="public-button public-button-small" to={startPath}>Get started <span aria-hidden="true">→</span></Link>
        </div>
      </header>

      <section className="public-hero" id="home">
        <div className="public-hero-copy">
          <h1>Expensio</h1>
          <p className="public-tagline">TRACK <span>•</span> PLAN <span>•</span> SAVE <span>•</span> GROW</p>
          <p>A simple expense tracker to manage your money better.</p>
          <div className="public-hero-actions">
            <Link className="public-button" to={startPath}>{startLabel} <span aria-hidden="true">→</span></Link>
            <a className="public-text-link" href="#how-it-works">How it works <span aria-hidden="true">↓</span></a>
          </div>
          <p className="public-hero-note">Track a little. Plan with confidence. Grow toward what matters.</p>
        </div>
        <div className="public-hero-art">
          <img src="/landing-expensio.webp" alt="A person planning expenses at a desk beside savings and budget charts" />
        </div>
      </section>

      <section className="public-highlights" id="features" aria-label="Expensio highlights">
        {highlights.map((item) => (
          <article className="public-highlight" key={item.title}>
            <span className="public-highlight-icon" aria-hidden="true">{item.icon}</span>
            <div><h2>{item.title}</h2><p>{item.description}</p></div>
          </article>
        ))}
      </section>

      <section className="public-section">
        <header className="public-section-heading">
          <span className="eyebrow">MADE FOR REAL LIFE</span>
          <h2>Money feels lighter when it makes sense.</h2>
          <p>Everything you need to build a clearer picture of spending, without the noise.</p>
        </header>
        <div className="public-info-grid">
          <article className="public-info-card"><span>01</span><h3>One calm overview</h3><p>See totals, budgets, and recent expenses together, so you always know where you stand.</p></article>
          <article className="public-info-card"><span>02</span><h3>Budgets that guide</h3><p>Set a limit that works for you and get a clear signal when spending is nearing it.</p></article>
          <article className="public-info-card"><span>03</span><h3>Trips in balance</h3><p>Track travel expenses by person and keep shared plans transparent for everyone.</p></article>
        </div>
      </section>

      <section className="public-section public-steps" id="how-it-works">
        <header className="public-section-heading">
          <span className="eyebrow">THREE SMALL STEPS</span>
          <h2>A good habit starts here.</h2>
          <p>Start with what you know today. Expensio helps turn it into a plan for tomorrow.</p>
        </header>
        <div className="public-info-grid">
          {steps.map((step) => <article className="public-info-card" key={step.number}>
            <span>{step.number}</span><h3>{step.title}</h3><p>{step.description}</p>
          </article>)}
        </div>
      </section>

      <section className="public-bottom-grid">
        <article className="public-note-card" id="pricing">
          <span className="eyebrow">SIMPLE BY DESIGN</span>
          <h2>Start free. Stay in control.</h2>
          <p>All the tools to track expenses, set budgets, and plan travel are ready when you are.</p>
          <Link className="public-inline-link" to={startPath}>{startLabel} →</Link>
        </article>
        <article className="public-note-card public-about-card" id="about">
          <span className="eyebrow">WHY EXPENSIO</span>
          <h2>Small steps can change the whole story.</h2>
          <p>Knowing where your money goes can ease everyday stress, support thoughtful choices, and bring bigger goals within reach.</p>
        </article>
      </section>

      <footer className="public-footer">
        <Link className="public-brand" to="/"><span aria-hidden="true">●</span> Expensio</Link>
        <p>Clearer spending, one small step at a time.</p>
        <a href="#top" onClick={(event) => { event.preventDefault(); window.scrollTo({ top: 0, behavior: "smooth" }); }}>Back to top ↑</a>
      </footer>
    </main>
  );
}
