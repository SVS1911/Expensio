import { Link } from "react-router-dom";
import { HeaderThemeToggle } from "./components/ThemeToggle.jsx";

const highlights = [
  { icon: "▥", title: "Track expenses", description: "Record, filter, edit, and review everyday purchases in one place." },
  { icon: "◎", title: "Plan your budget", description: "Set a spending limit and see your progress beside your expense total." },
  { icon: "✳", title: "Manage trip spending", description: "Add travel companions and see trip costs grouped by person." }
];

const steps = [
  { number: "01", title: "Create your account", description: "Register with your name, email, and password. Sign in any time to see your personal tracker." },
  { number: "02", title: "Record an expense", description: "Open Expenses, enter a title, amount, category, and date, then add a note if useful. Use search and date or category filters to find entries later; edit or delete a record when plans change." },
  { number: "03", title: "Set a spending limit", description: "From Overview, enter a comfortable total budget and save it. Your dashboard compares the limit with spending so far and alerts you if the limit is exceeded." },
  { number: "04", title: "Plan travel together", description: "Open Travel, add your companions, and set a trip limit. Add each travel expense to the right person, then review the trip total and each traveler's share." }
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
          {!authenticated && <Link className="public-login-link" to="/login">Log in</Link>}
          <HeaderThemeToggle />
          <Link className="public-button public-button-small public-overview-button" to="/dashboard">Overview</Link>
          <Link className="public-button public-button-small" to={startPath}>Get started <span aria-hidden="true">→</span></Link>
        </div>
      </header>

      <section className="public-hero" id="home">
        <div className="public-hero-copy">
          <h1>Expensio</h1>
          <p className="public-tagline">TRACK <span>•</span> PLAN <span>•</span> SAVE <span>•</span> GROW</p>
          <p>Expensio helps you understand where your money goes, plan a budget that works for you, and keep personal and shared travel spending organized.</p>
          <div className="public-hero-actions">
            <Link className="public-button" to={startPath}>{startLabel} <span aria-hidden="true">→</span></Link>
            <a className="public-text-link" href="#how-it-works">How it works <span aria-hidden="true">↓</span></a>
          </div>
          <p className="public-hero-note">Track spending. Set limits. Make confident choices.</p>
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
          <h2>A clear view of the tools you can use.</h2>
          <p>Use your overview to understand your money, and the dedicated pages to keep everyday and travel expenses up to date.</p>
        </header>
        <div className="public-info-grid">
          <article className="public-info-card"><span>01</span><h3>Overview dashboard</h3><p>See your total spend, number of expenses, budget progress, and recent activity as soon as you sign in. Use the quick links to jump into regular or travel expenses.</p><Link className="public-inline-link" to="/dashboard">Open Overview →</Link></article>
          <article className="public-info-card"><span>02</span><h3>Expense records</h3><p>Add a title, amount, category, date, and optional description. Search your records, filter by category or date range, and edit or remove an entry whenever needed.</p><Link className="public-inline-link" to="/expenses">Go to Expenses →</Link></article>
          <article className="public-info-card"><span>03</span><h3>Budgets and progress</h3><p>Set your regular and travel spending limits from their overview pages. Compare the amount spent with your limit and adjust the limit when your plan changes.</p><Link className="public-inline-link" to="/dashboard">Set a budget →</Link></article>
        </div>
      </section>

      <section className="public-section public-steps" id="how-it-works">
        <header className="public-section-heading">
          <span className="eyebrow">THREE SMALL STEPS</span>
          <h2>How to use Expensio, step by step.</h2>
          <p>Start with an account, keep your records current, and use your totals to make your next decision.</p>
        </header>
        <div className="public-info-grid">
          {steps.map((step) => <article className="public-info-card" key={step.number}>
            <span>{step.number}</span><h3>{step.title}</h3><p>{step.description}</p>
          </article>)}
        </div>
      </section>

      <section className="public-section" id="travel-guide">
        <header className="public-section-heading">
          <span className="eyebrow">MORE WAYS TO STAY ORGANIZED</span>
          <h2>Your account, trips, and updates in one place.</h2>
          <p>Expensio keeps the details easy to find, whether you are reviewing your profile or planning a trip with others.</p>
        </header>
        <div className="public-info-grid">
          <article className="public-info-card"><span>05</span><h3>Travel companions</h3><p>Save each traveler's name and email, optionally add a photo, and assign trip expenses to the right person. Open a traveler's details to review their purchases; send an expense summary by email when email delivery is configured.</p><Link className="public-inline-link" to="/travel">Explore Travel →</Link></article>
          <article className="public-info-card"><span>06</span><h3>Notifications</h3><p>Check Notifications for expense and spending-limit updates. Mark individual items or the whole inbox as read to keep track of what you have reviewed. Email alerts depend on your profile preference and the server's email setup.</p><Link className="public-inline-link" to="/notifications">View Notifications →</Link></article>
          <article className="public-info-card"><span>07</span><h3>Profile and appearance</h3><p>Update your name, email, password, and email-alert preference in Profile. Choose either color palette and switch between light and dark display modes. The profile page also lets you permanently delete your account and its saved data.</p><Link className="public-inline-link" to="/profile">Manage your profile →</Link></article>
        </div>
      </section>

      <section className="public-bottom-grid">
        <article className="public-note-card" id="pricing">
          <span className="eyebrow">SIMPLE BY DESIGN</span>
          <h2>Everything is ready in your account.</h2>
          <p>Once registered, use Overview, Expenses, Travel, Notifications, and Profile from the app header. Add your spending as it happens to keep your totals useful.</p>
          <Link className="public-inline-link" to={startPath}>{startLabel} →</Link>
        </article>
        <article className="public-note-card public-about-card" id="about">
          <span className="eyebrow">OUR VIEW</span>
          <h2>Clarity makes room for better choices.</h2>
          <p>We believe managing money should feel understandable and useful, not overwhelming. Small, consistent records can help you notice habits, stay within a plan, and work toward what matters to you.</p>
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
