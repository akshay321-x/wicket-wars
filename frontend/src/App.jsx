
import { useState, useEffect, useCallback, useRef } from "react";
import {
  Activity, ArrowRight, Award, Brain, CalendarDays, Check,
  ChevronRight, Flame, Gift, Lightbulb, Menu, Moon, Sun,
  Trophy, X, Zap, RefreshCw, Target, PartyPopper, Sparkles, Timer,
  Camera, MessageCircle, Copy, Share2
} from "lucide-react";
import "./index.css";
import "./prediction-ui.css";
import "./demo-replay.css";
import "./demo-visuals.css";
import "./social-share.css";

const API_BASE = (import.meta.env.VITE_API_BASE_URL || "http://localhost:8000").replace(/\/$/, "");
const navItems = ["Home", "Live Matches", "Demo Match", "Challenges", "Leaderboard", "Rewards"];

function formatFixture(match) {
  const date = match.starting_at ? new Date(match.starting_at) : null;
  return {
    id: match.id,
    league: match.league?.name || "Cricket",
    round: match.round || match.type || "Match",
    date: date ? date.toLocaleDateString("en-IN", {
      day: "numeric", month: "short", year: "numeric"
    }) : "Date unavailable",
    time: date ? date.toLocaleTimeString("en-IN", {
      hour: "2-digit", minute: "2-digit", timeZone: "Asia/Kolkata"
    }) + " IST" : "",
    home: match.home_team?.name || "TBD",
    away: match.away_team?.name || "TBD",
    homeCode: match.home_team?.code || "HOME",
    awayCode: match.away_team?.code || "AWAY",
    homeLogo: match.home_team?.logo,
    awayLogo: match.away_team?.logo,
    status: match.status,
    category: match.category,
    startingAt: match.starting_at
  };
}

function Brand() {
  return (
    <div className="brand">
      <div className="brand-mark">W</div>
      <div>
        <div className="brand-name">WICKET WARS</div>
        <div className="brand-tagline">Predict. Compete. Rule the Pitch.</div>
      </div>
    </div>
  );
}

function Header({ theme, setTheme, active, setActive, user, points, onAccountClick }) {
  const [menuOpen, setMenuOpen] = useState(false);

  return (
    <header className="topbar">
      <div className="nav-inner">
        <Brand />
        <nav className={menuOpen ? "nav-links nav-open" : "nav-links"}>
          {navItems.map((item) => (
            <button
              key={item}
              className={`nav-link ${active === item ? "nav-active" : ""}`}
              onClick={() => {
                setActive(item);
                setMenuOpen(false);
              }}
            >
              {item}
            </button>
          ))}
        </nav>
        <div className="nav-actions">
          <button
            className="theme-toggle"
            onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
            aria-label="Toggle theme"
          >
            {theme === "dark" ? <Sun size={16} /> : <Moon size={16} />}
            <span>{theme === "dark" ? "Light" : "Dark"}</span>
          </button>
          <div className="user-points">
            <Flame size={15} />
            <strong>{user ? `${points.toLocaleString("en-IN")} PTS` : "GUEST"}</strong>
          </div>
          <button className="profile-button" aria-label="Account" onClick={onAccountClick}>
            <span>{user ? user.username.slice(0, 2).toUpperCase() : "?"}</span>
            <b>{user ? user.username : "Sign in"}</b>
          </button>
          <button
            className="mobile-menu"
            onClick={() => setMenuOpen(!menuOpen)}
            aria-label="Toggle menu"
          >
            {menuOpen ? <X /> : <Menu />}
          </button>
        </div>
      </div>
    </header>
  );
}

function AuthPanel({ onClose, onAuthenticated, user, onLogout }) {
  const [mode, setMode] = useState("login");
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const submit = async (event) => {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const isRegister = mode === "register";
      const response = await fetch(`${API_BASE}/api/auth/${isRegister ? "register" : "login"}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(isRegister
          ? { username: username.trim(), email: email.trim(), password }
          : { username_or_email: username.trim(), password })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Authentication failed.");
      onAuthenticated(data.user, data.access_token);
      onClose();
    } catch (err) {
      setError(err.message || "Unable to connect to the server.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="account-backdrop" onMouseDown={(event) => {
      if (event.target === event.currentTarget) onClose();
    }}>
      <section className="account-modal panel" role="dialog" aria-modal="true" aria-label="WICKET WARS account">
        {user ? (
          <>
            <button className="account-close" onClick={onClose} aria-label="Close"><X size={20} /></button>
            <p className="eyebrow">WICKET WARS ACCOUNT</p>
            <h2>{user.username}</h2>
            <p className="muted-text">Signed in as {user.email}</p>
            <button className="secondary-button full-button" onClick={onLogout}>Sign out</button>
          </>
        ) : (
        <>
        <button className="account-close" onClick={onClose} aria-label="Close"><X size={20} /></button>
        <p className="eyebrow">WICKET WARS ACCOUNT</p>
        <h2>{mode === "login" ? "Welcome back" : "Create your account"}</h2>
        <p className="muted-text">Sign in to lock predictions and track your points.</p>
        <form onSubmit={submit} className="account-form">
          <label>{mode === "login" ? "Username or email" : "Username"}
            <input value={username} onChange={(event) => setUsername(event.target.value)} required minLength={mode === "register" ? 3 : 1} autoComplete="username" />
          </label>
          {mode === "register" && <label>Email
            <input type="email" value={email} onChange={(event) => setEmail(event.target.value)} required autoComplete="email" />
          </label>}
          <label>Password
            <input type="password" value={password} onChange={(event) => setPassword(event.target.value)} required minLength={mode === "register" ? 8 : 1} autoComplete={mode === "register" ? "new-password" : "current-password"} />
          </label>
          {error && <p className="account-error">{error}</p>}
          <button className="primary-button full-button" type="submit" disabled={busy}>
            {busy ? "Please wait..." : mode === "login" ? "Sign in" : "Create account"}
          </button>
        </form>
        <button className="account-switch" onClick={() => { setMode(mode === "login" ? "register" : "login"); setError(""); }}>
          {mode === "login" ? "New to WICKET WARS? Create an account" : "Already registered? Sign in"}
        </button>
        <p className="fine-print">Your account session is secured with a token-based sign-in.</p>
        </>
        )}
      </section>
    </div>
  );
}

function TeamLogo({ logo, name, code, alternate = false }) {
  return (
    <div className={`team-logo ${alternate ? "team-logo-alt" : ""}`}>
      {logo ? (
        <img
          src={logo}
          alt={name}
          onError={(event) => {
            event.currentTarget.style.display = "none";
            event.currentTarget.parentElement.textContent = code;
          }}
        />
      ) : code}
    </div>
  );
}

// Country metadata verified against Sportmonks country records.
const COUNTRY_FLAGS = {
  146: {
    name: "South Africa",
    iso2: "za",
    flag: "https://cdn.sportmonks.com/images/countries/png/short/za.png",
  },
};

function CountryFlag({ countryId }) {
  const country = COUNTRY_FLAGS[countryId];
  if (!country) return null;

  return (
    <img
      className="demo-country-flag"
      src={country.flag}
      alt={`${country.name} flag`}
      title={country.name}
      loading="lazy"
    />
  );
}

function DemoPlayerVisual({ name, profile, role, fallback }) {
  const [imageFailed, setImageFailed] = useState(false);
  const imageUrl = profile?.image_url;

  useEffect(() => {
    setImageFailed(false);
  }, [imageUrl]);

  return (
    <div className="demo-player-card">
      <div className="demo-player-avatar-wrap">
        {imageUrl && !imageFailed ? (
          <img
            className="demo-player-avatar demo-player-photo"
            src={imageUrl}
            alt={name || profile?.name || role}
            onError={() => setImageFailed(true)}
          />
        ) : (
          <div className="demo-player-avatar">
            {fallback(name || profile?.name)}
          </div>
        )}
        {profile?.is_captain && (
          <span className="demo-captain-badge" title="Team captain">C</span>
        )}
      </div>
      <span className="demo-player-role">
        {role === "BATTER" ? "🏏 BATTER" : "⚡ BOWLER"}
      </span>
      <strong>{name || profile?.name || "—"}</strong>
      <div className="demo-player-meta">
        <CountryFlag countryId={profile?.country_id} />
        {profile?.is_wicketkeeper && <span className="demo-player-tag">WK</span>}
        {profile?.is_captain && <span className="demo-player-tag">CAPTAIN</span>}
      </div>
    </div>
  );
}

function MatchCard({ match, onEnter }) {
  return (
    <article className="match-card">
      <div className="match-card-top">
        <span className="league-label">{match.league}</span>
        <span className={`status-pill ${match.category === "live" ? "live-match-pill" : "upcoming-pill"}`}>
          {match.category === "live" ? "LIVE" : "UPCOMING"}
        </span>
      </div>
      <div className="match-round">{match.round}</div>
      <div className="teams-row">
        <div className="team">
          <TeamLogo logo={match.homeLogo} name={match.home} code={match.homeCode} />
          <span>{match.home}</span>
        </div>
        <span className="versus">VS</span>
        <div className="team">
          <TeamLogo logo={match.awayLogo} name={match.away} code={match.awayCode} alternate />
          <span>{match.away}</span>
        </div>
      </div>
      <div className="match-time">
        <CalendarDays size={14} />
        {match.date} · {match.time}
      </div>
      <button className="primary-button full-button" onClick={() => onEnter(match)}>
        Explore Match <ArrowRight size={16} />
      </button>
    </article>
  );
}

function ChallengeCard({ selected, setSelected }) {
  const teams = ["Melbourne Renegades", "Perth Scorchers"];

  return (
    <section className="panel challenge-panel">
      <div className="panel-heading">
        <div className="heading-with-icon">
          <Zap size={18} className="accent-icon" />
          <h3>Featured Challenge</h3>
        </div>
        <span className="reward-pill">+250 PTS</span>
      </div>
      <p className="eyebrow">UPCOMING BBL · MATCH 1</p>
      <h2 className="challenge-question">Who will win the opening match?</h2>
      <p className="muted-text">Make your call before the match begins.</p>
      <div className="choice-list">
        {teams.map((team) => (
          <button
            key={team}
            className={`choice-button ${selected === team ? "choice-selected" : ""}`}
            onClick={() => setSelected(team)}
          >
            <span>{team}</span>
            {selected === team ? <Check size={18} /> : <ChevronRight size={18} />}
          </button>
        ))}
      </div>
      <button
        className="primary-button full-button"
        disabled={!selected}
        onClick={() => window.alert("This is a preview selection. Prediction submission will be connected to the backend in the next milestone.")}
      >
        Lock My Prediction <Zap size={16} />
      </button>
      <p className="fine-print">Preview interaction · No points have been deducted.</p>
    </section>
  );
}

function ScrollReveal({ children, className = "", delay = 0 }) {
  const elementRef = useRef(null);

  useEffect(() => {
    const element = elementRef.current;
    if (!element) return undefined;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      element.classList.add("is-visible");
      return undefined;
    }
    const observer = new IntersectionObserver(([entry]) => {
      if (entry.isIntersecting) {
        element.classList.add("is-visible");
        observer.unobserve(element);
      }
    }, { threshold: 0.14, rootMargin: "0px 0px -35px 0px" });
    observer.observe(element);
    return () => observer.disconnect();
  }, []);

  return <div ref={elementRef} className={`scroll-reveal ${className}`} style={{ "--reveal-delay": `${delay}ms` }}>{children}</div>;
}

function HomeDashboard({ onEnter, onDemoClick }) {
  const [selected, setSelected] = useState("");
  const [matches, setMatches] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadMatches = useCallback(async () => {
    try {
      setLoading(true);
      setError("");
      const response = await fetch(`${API_BASE}/api/matches?days=30`);
      if (!response.ok) throw new Error("Unable to load matches from server.");
      const data = await response.json();
      setMatches((data.matches || []).map(formatFixture));
    } catch (err) {
      setError(err.message || "Something went wrong.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { loadMatches(); }, [loadMatches]);

  const liveMatches = matches.filter((match) => match.category === "live");
  const upcomingMatches = matches.filter((match) => match.category === "upcoming");

  return (
    <main className="home-story">
      <section className="story-hero">
        <div className="story-hero-glow" />
        <div className="story-hero-copy">
          <span className="story-kicker"><span className="story-kicker-dot" /> YOUR AI CRICKET COMPANION</span>
          <h1>Dost busy hain toh kya hua,</h1>
          <p className="story-lead">Ball-by-ball commentary aur win probability ke liye <strong>AI saath hai.</strong></p>
          <div className="story-hero-actions">
            <button className="story-primary" onClick={onDemoClick}>Meet your AI companion <ArrowRight size={18}/></button>
            <button className="story-secondary" onClick={() => document.getElementById("story-how")?.scrollIntoView({ behavior: "smooth" })}>See how it works <ChevronRight size={17}/></button>
          </div>
          <div className="story-trust-line"><span><Activity size={15}/> Smart match insights</span><span><Brain size={15}/> AI cricket companion</span><span><Zap size={15}/> Your call, every ball</span></div>
        </div>
        <div className="story-hero-stage story-hero-image-stage" aria-label="A batter playing an attacking shot in a floodlit cricket stadium">
          <img className="story-cricket-image" src="/wicket-wars-cricket-thrill.png" alt="A batter playing an attacking shot under the lights in a packed cricket stadium" />
          <div className="image-insight-card"><span className="chat-label">AI MATCH INSIGHT</span><strong>That one looks big!</strong><small>Read the clues. Make your call.</small></div>
          <div className="image-live-pill"><span className="stage-live-dot"/> EVERY BALL HAS A STORY</div>
        </div>
        <div className="hero-scroll-cue"><span/> SCROLL TO EXPLORE</div>
      </section>

      <section className="story-problem" id="story-how">
        <ScrollReveal className="problem-copy">
          <span className="story-kicker">01 / THE MOMENT EVERY FAN KNOWS</span>
          <h2>“I think this ball is<br/><em>going for a boundary!”</em></h2>
          <p>The match is on. The bowler changes pace, a fielder moves in, and you spot something others might miss. You want someone to hear your theory, challenge your call and share the excitement.</p>
          <p className="problem-emphasis">Cricket is not just about knowing the score. The real thrill is guessing what happens next.</p>
        </ScrollReveal>
        <ScrollReveal className="problem-visual" delay={120}>
          <div className="fan-window"><div className="fan-window-top"><span/><span/><span/><small> MATCH DAY · YOUR LIVING ROOM</small></div><div className="fan-stadium"><div className="fan-score">148<span>/4</span><small>17.2 OVERS</small></div><div className="fan-batter">🏏</div><div className="fan-crowd">✦　✦　✦　✦　✦</div></div><div className="fan-thought"><span>YOU</span> That one is out of the ground!</div></div>
          <div className="friend-absence"><MessageCircle size={18}/><span>The best part of match day<br/><b>is sharing the moment.</b></span></div>
        </ScrollReveal>
      </section>

      <section className="story-companion">
        <ScrollReveal className="companion-copy">
          <span className="story-kicker">02 / YOUR CRICKET COMPANION</span>
          <h2>More than a scoreboard.<br/><em>A companion who reads the game.</em></h2>
          <p>WICKET WARS uses verified match data and AI to surface simple clues, helping you understand the game, anticipate the next delivery and enjoy every moment.</p>
          <div className="companion-points"><span><Check size={16}/> Context from real match events</span><span><Check size={16}/> Clear insights, without information overload</span><span><Check size={16}/> Make your prediction before the delivery</span></div>
        </ScrollReveal>
        <ScrollReveal className="companion-chat-demo" delay={140}>
          <div className="chat-demo-top"><div className="chat-avatar"><Brain size={20}/></div><div><b>WICKET WARS AI COMPANION</b><small>YOUR MATCH COMPANION</small></div><span className="chat-online">● READY</span></div>
          <div className="chat-bubble ai-bubble"><small>AI COMPANION</small><p>Look at the last two deliveries. The bowler has taken pace off. The batter may be expecting another quicker ball.</p><div className="evidence-chip"><Activity size={13}/> Based on recent match events</div></div>
          <div className="chat-bubble user-bubble"><small>YOUR CALL</small><p>I think he's going to play a big shot.</p></div>
          <div className="chat-bubble ai-bubble final-bubble"><small>AI COMPANION</small><p>Bold call. Let's see what happens.</p></div>
          <div className="chat-demo-footer"><span>THE CONVERSATION STARTS BEFORE THE BALL.</span><Sparkles size={16}/></div>
        </ScrollReveal>
      </section>

      <section className="story-loop">
        <ScrollReveal className="loop-heading"><span className="story-kicker">03 / THE WICKET WARS EXPERIENCE</span><h2>One delivery.<br/><em>Four ways to experience it.</em></h2><p>Understand the moment, make your call, see the result and sharpen your cricket instincts.</p></ScrollReveal>
        <div className="loop-steps">
          <ScrollReveal className="loop-step" delay={0}><div className="loop-number">01</div><div className="loop-icon"><Lightbulb size={26}/></div><h3>Understand</h3><p>Get two contextual clues before the next delivery.</p><span>READ THE GAME</span></ScrollReveal>
          <ScrollReveal className="loop-step" delay={100}><div className="loop-number">02</div><div className="loop-icon"><Target size={26}/></div><h3>Predict</h3><p>Make your call: boundary, wicket, dot ball or something unexpected.</p><span>MAKE YOUR CALL</span></ScrollReveal>
          <ScrollReveal className="loop-step" delay={200}><div className="loop-number">03</div><div className="loop-icon"><Zap size={26}/></div><h3>Reveal</h3><p>See what happened and compare your prediction with the actual delivery.</p><span>FEEL THE MOMENT</span></ScrollReveal>
          <ScrollReveal className="loop-step" delay={300}><div className="loop-number">04</div><div className="loop-icon"><Trophy size={26}/></div><h3>Learn and compete</h3><p>Build your cricket instincts, earn points and challenge other fans.</p><span>KEEP THE GAME ALIVE</span></ScrollReveal>
        </div>
      </section>

      <section className="story-xray">
        <ScrollReveal className="xray-copy"><span className="story-kicker">04 / THE SIGNATURE EXPERIENCE</span><h2>See what the<br/><em>scoreboard can't tell you.</em></h2><p>Pitch X-Ray turns verified match evidence into two simple clues, giving you something meaningful to think about before the bowler runs in.</p><button className="story-primary" onClick={onDemoClick}>Explore Pitch X-Ray <ArrowRight size={18}/></button></ScrollReveal>
        <ScrollReveal className="xray-board" delay={130}><div className="xray-top"><span>WICKET WARS / PITCH X-RAY</span><span className="xray-live"><i/> MATCH INSIGHT</span></div><div className="xray-pitch"><div className="xray-wicket"><i/><i/><i/></div><div className="xray-line line-one"/><div className="xray-line line-two"/><div className="xray-marker marker-one">01</div><div className="xray-marker marker-two">02</div><div className="xray-ball-graphic"/></div><div className="xray-clues"><div><span>CLUE 01</span><b>BOWLER'S PACE</b><small>Has the bowler changed his pace?</small></div><div><span>CLUE 02</span><b>BATTER'S INTENT</b><small>Is the batter setting up to attack?</small></div></div><small className="xray-disclaimer">Illustrative interface. Actual clues depend on available verified match data.</small></ScrollReveal>
      </section>

      <section className="story-final-cta">
        <div className="cta-glow"/><ScrollReveal><span className="story-kicker">YOUR CRICKET. YOUR CALL.</span><h2>Make every ball<br/><em>a conversation.</em></h2><p>Don't just follow the score. Understand the game, predict the moment and experience every delivery.</p><div className="story-hero-actions"><button className="story-primary" onClick={onDemoClick}>Start the experience <ArrowRight size={18}/></button><button className="story-secondary" onClick={() => document.getElementById("matches-section")?.scrollIntoView({ behavior: "smooth" })}>Explore live matches <ChevronRight size={17}/></button></div></ScrollReveal>
      </section>

      {error && <div className="empty-live story-match-error"><Activity size={22}/><div><h3>Couldn't load match data</h3><p>{error} Check that the backend is running.</p><button className="secondary-button" onClick={loadMatches}>Retry</button></div></div>}

      <section className="match-hub" id="matches-section">
        <div className="match-hub-heading"><div><span className="story-kicker">THE ACTION CONTINUES</span><h2>Step into the match.</h2><p>Explore verified fixtures and enter a match arena when the action is on.</p></div><button className="match-hub-demo" onClick={onDemoClick}><Zap size={16}/> Try historical demo</button></div>
        <div className="match-hub-grid">
          <div className="match-hub-main">
            <section className="section-block"><div className="section-heading"><div><p className="eyebrow">HAPPENING NOW</p><h2>Live Match Arenas</h2></div><span className="section-count">{liveMatches.length} LIVE</span></div>
              {loading ? <div className="empty-live">Loading live matches...</div> : liveMatches.length === 0 ? <div className="empty-live"><div className="empty-icon"><Activity size={24}/></div><div><h3>No confirmed live matches right now</h3><p>Live matches will automatically appear here when available. Try the historical demo to experience WICKET WARS now.</p><button className="secondary-button" onClick={onDemoClick}>Play demo match <ArrowRight size={15}/></button></div></div> : <div className="matches-grid">{liveMatches.map((match) => <MatchCard key={match.id} match={match} onEnter={onEnter}/>)}</div>}
            </section>
            <section className="section-block"><div className="section-heading"><div><p className="eyebrow">COMING UP</p><h2>Upcoming Matches</h2></div><span className="section-count">{loading ? "LOADING" : `${upcomingMatches.length} FIXTURES`}</span></div>
              {loading ? <div className="empty-live">Loading upcoming fixtures...</div> : upcomingMatches.length === 0 ? <div className="empty-live">No upcoming fixtures found.</div> : <div className="matches-grid">{upcomingMatches.map((match) => <MatchCard key={match.id} match={match} onEnter={onEnter}/>)}</div>}
            </section>
          </div>
          <aside className="match-hub-side"><section className="panel challenge-panel"><div className="panel-heading"><div className="heading-with-icon"><Zap size={18} className="accent-icon"/><h3>Featured Challenge</h3></div><span className="reward-pill">+250 PTS</span></div><p className="eyebrow">UPCOMING BBL · SAMPLE CHALLENGE</p><h2 className="challenge-question">Who will win the opening match?</h2><p className="muted-text">Make your call before the match begins.</p><div className="choice-list">{["Melbourne Renegades", "Perth Scorchers"].map((team) => <button key={team} className={`choice-button ${selected === team ? "choice-selected" : ""}`} onClick={() => setSelected(team)}><span>{team}</span>{selected === team ? <Check size={18}/> : <ChevronRight size={18}/>}</button>)}</div><p className="fine-print">Sample challenge preview — no real contest entry or points are awarded.</p></section>
            <section className="panel insight-panel"><div className="panel-heading"><div className="heading-with-icon"><Brain size={18} className="ai-icon"/><h3>AI Pitch Insight</h3></div><span className="ai-tag">AI COMPANION</span></div><p className="insight-title">Understand the game beyond the scoreboard.</p><p className="muted-text">Contextual clues are generated from available verified match statistics and events.</p><div className="insight-footer"><span>FACTS + AI INTERPRETATION</span><Brain size={16}/></div></section>
          </aside>
        </div>
      </section>
    </main>
  );
}

function Scoreboard({ scoreboard, match }) {
  if (!scoreboard?.length) {
    return (
      <div className="arena-empty">
        <CalendarDays size={22} />
        <div>
          <h3>Match has not started</h3>
          <p>The live scoreboard will appear here once verified match data is available.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="scoreboard-list">
      {scoreboard.map((inning, index) => {
        const teamName =
          inning.team_id === match.homeTeamId ? match.home :
          inning.team_id === match.awayTeamId ? match.away :
          `Innings ${inning.innings}`;

        return (
          <div className="scoreboard-row" key={`${inning.innings}-${index}`}>
            <div>
              <strong>{teamName}</strong>
              <span>Innings {inning.innings}</span>
            </div>
            <div className="scoreboard-score">
              <strong>{inning.runs ?? 0}/{inning.wickets ?? 0}</strong>
              <span>{inning.overs || "0 overs"}</span>
            </div>
          </div>
        );
      })}
    </div>
  );
}

function InsightContent({ intelligence, loading, error }) {
  if (loading) {
    return <div className="arena-message"><RefreshCw size={18} className="spin-icon" /> Loading match intelligence...</div>;
  }

  if (error) {
    return <div className="arena-message"><p>{error}</p></div>;
  }

  if (!intelligence || intelligence.status === "not_live") {
    return (
      <div className="arena-message">
        <Brain size={22} />
        <div>
          <h3>AI analysis activates when the match goes live</h3>
          <p>WICKET WARS will generate a shared strategic insight for the over and a contextual clue for the upcoming delivery.</p>
        </div>
      </div>
    );
  }

  if (intelligence.status === "awaiting_deliveries") {
    return <div className="arena-message">Waiting for verified ball-by-ball data from the match provider.</div>;
  }

  if (intelligence.status !== "ready" && intelligence.status !== "over_insight_ready") {
    return <div className="arena-message">Match intelligence is not available yet. It will retry on the next refresh.</div>;
  }

  const over = intelligence.over_insight;
  const clue = intelligence.delivery_clue;

  return (
    <div className="intelligence-content">
      {over && (
        <section className="intelligence-block">
          <span className="ai-tag">OVER STRATEGY · OVER {intelligence.over_number ?? over.over_number ?? "—"}</span>
          <h3>{over.title || "Strategic overview"}</h3>
          <p>{over.summary || "Strategic insight generated from match context."}</p>
          {Array.isArray(over.key_observations) && over.key_observations.length > 0 && (
            <ul className="insight-bullets">
              {over.key_observations.map((item, index) => <li key={index}>{item}</li>)}
            </ul>
          )}
          {over.what_to_watch && (
            <p className="insight-watch"><strong>What to watch:</strong> {Array.isArray(over.what_to_watch) ? over.what_to_watch.join(" · ") : over.what_to_watch}</p>
          )}
        </section>
      )}

      {clue && (
        <section className="intelligence-block delivery-clue">
          <span className="ai-tag">NEXT DELIVERY CLUE</span>
          <h3>{clue.headline || "Read the next delivery"}</h3>
          <p>{clue.clue}</p>
          {Array.isArray(clue.supporting_evidence) && clue.supporting_evidence.length > 0 && (
            <ul className="insight-bullets">
              {clue.supporting_evidence.map((item, index) => <li key={index}>{item}</li>)}
            </ul>
          )}
          {clue.watch_for && <p className="insight-watch"><strong>Watch for:</strong> {Array.isArray(clue.watch_for) ? clue.watch_for.join(" · ") : clue.watch_for}</p>}
        </section>
      )}

      {(over?.confidence || clue?.confidence) && (
        <p className="fine-print">
          AI confidence: {clue?.confidence || over?.confidence}
          {" · "}AI-generated interpretation, not a guaranteed outcome.
        </p>
      )}
    </div>
  );
}

function MatchDetail({ match, onBack, user, token, onLoginRequest, onPointsUpdated }) {
  const [details, setDetails] = useState(null);
  const [predictionRound, setPredictionRound] = useState(null);
  const [predictionChoice, setPredictionChoice] = useState("");
  const [predictionBusy, setPredictionBusy] = useState(false);
  const [predictionSubmitted, setPredictionSubmitted] = useState(false);
  const [predictionMessage, setPredictionMessage] = useState("");
  const [intelligence, setIntelligence] = useState(null);
  const [loading, setLoading] = useState(true);
  const [intelligenceLoading, setIntelligenceLoading] = useState(true);
  const [error, setError] = useState("");
  const [intelligenceError, setIntelligenceError] = useState("");
  const [lastUpdated, setLastUpdated] = useState(null);

  const loadMatch = useCallback(async (showLoader = false) => {
    try {
      if (showLoader) setLoading(true);
      setError("");
      const response = await fetch(`${API_BASE}/api/matches/${match.id}`);
      if (!response.ok) throw new Error("Could not load match details.");
      const data = await response.json();
      setDetails(data);
      setLastUpdated(new Date());
    } catch (err) {
      setError(err.message || "Unable to load match details.");
    } finally {
      setLoading(false);
    }
  }, [match.id]);

  const loadIntelligence = useCallback(async () => {
    try {
      setIntelligenceError("");
      setIntelligenceLoading(true);
      const response = await fetch(`${API_BASE}/api/matches/${match.id}/intelligence`);
      if (!response.ok) throw new Error("AI intelligence endpoint is temporarily unavailable.");
      const data = await response.json();
      setIntelligence(data);
    } catch (err) {
      setIntelligenceError(err.message || "Unable to load AI intelligence.");
    } finally {
      setIntelligenceLoading(false);
    }
  }, [match.id]);

  const loadPredictionRound = useCallback(async () => {
    try {
      const response = await fetch(`${API_BASE}/api/matches/${match.id}/prediction`);
      if (!response.ok) throw new Error("Unable to check prediction round.");
      const data = await response.json();
      setPredictionRound(data.available ? data : null);
      if (data.available) {
        setPredictionMessage("");
      } else {
        setPredictionChoice("");
      }
    } catch (err) {
      setPredictionMessage(err.message || "Unable to check prediction round.");
    }
  }, [match.id]);

  const submitPrediction = async () => {
    if (!user) {
      onLoginRequest();
      return;
    }
    if (!predictionRound || !predictionChoice || predictionBusy || predictionSubmitted) return;

    setPredictionBusy(true);
    setPredictionMessage("");
    try {
      const response = await fetch(`${API_BASE}/api/matches/${match.id}/prediction`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ user_id: user.id, choice: predictionChoice })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Prediction could not be submitted.");
      setPredictionSubmitted(true);
      setPredictionMessage("Prediction locked successfully. Good luck!");
      onPointsUpdated();
    } catch (err) {
      setPredictionMessage(err.message || "Prediction submission failed.");
    } finally {
      setPredictionBusy(false);
    }
  };

  useEffect(() => {
    loadMatch(true);
    loadIntelligence();
    loadPredictionRound();

    if (match.category !== "live") return undefined;

    const timer = window.setInterval(() => {
      loadMatch(false);
      loadIntelligence();
      loadPredictionRound();
    }, 10000);

    return () => window.clearInterval(timer);
  }, [match.id, match.category, loadMatch, loadIntelligence, loadPredictionRound]);

  useEffect(() => {
    setPredictionChoice("");
    setPredictionSubmitted(false);
  }, [predictionRound?.round_id]);

  const fixture = details?.fixture || {};
  const scoreboard = details?.scoreboard || [];
  const recent = details?.recent_deliveries || [];
  const isLive = match.category === "live";

  return (
    <main className="page-container">
      <button className="back-button" onClick={onBack}>← Back to Home</button>

      <section className="panel detail-panel arena-header">
        <div className="arena-topline">
          <span className="eyebrow">{match.league} · {match.round}</span>
          <span className={`status-pill ${isLive ? "live-match-pill" : "upcoming-pill"}`}>
            {isLive ? "LIVE MATCH" : "UPCOMING MATCH"}
          </span>
        </div>
        <h1>Match Arena</h1>
        <div className="detail-teams">
          <div>
            <TeamLogo logo={match.homeLogo} name={match.home} code={match.homeCode} />
            <h2>{match.home}</h2>
          </div>
          <span className="versus">VS</span>
          <div>
            <TeamLogo logo={match.awayLogo} name={match.away} code={match.awayCode} alternate />
            <h2>{match.away}</h2>
          </div>
        </div>
        <p className="muted-text">{match.date} · {match.time}</p>
      </section>

      <div className="arena-grid">
        <div className="arena-main-column">
          <section className="panel arena-panel">
            <div className="panel-heading">
              <div className="heading-with-icon"><Activity size={18} className="accent-icon" /><h3>Live Scoreboard</h3></div>
              <span className="muted-text">{lastUpdated ? `Updated ${lastUpdated.toLocaleTimeString()}` : "Connecting"}</span>
            </div>
            {loading ? (
              <div className="arena-message">Loading match score...</div>
            ) : error ? (
              <div className="arena-message arena-error">
                <p>{error}</p>
                <button className="secondary-button" onClick={() => loadMatch(true)}>Retry</button>
              </div>
            ) : (
              <Scoreboard
                scoreboard={scoreboard}
                match={{
                  ...match,
                  homeTeamId: fixture.localteam?.id || fixture.localteam_id,
                  awayTeamId: fixture.visitorteam?.id || fixture.visitorteam_id
                }}
              />
            )}
          </section>

          <section className="panel arena-panel">
            <div className="panel-heading">
              <div className="heading-with-icon"><Brain size={18} className="ai-icon" /><h3>AI Match Intelligence</h3></div>
              <span className="ai-tag">GEMINI POWERED</span>
            </div>
            <InsightContent
              intelligence={intelligence}
              loading={intelligenceLoading}
              error={intelligenceError}
            />
            <button className="secondary-button arena-refresh" onClick={loadIntelligence}>
              <RefreshCw size={14} /> Refresh AI insight
            </button>
          </section>

          <section className="panel arena-panel">
            <div className="panel-heading">
              <div className="heading-with-icon"><Activity size={18} className="accent-icon" /><h3>Recent Deliveries</h3></div>
              <span className="muted-text">{recent.length} events</span>
            </div>
            {recent.length === 0 ? (
              <div className="arena-message">Ball-by-ball events will appear here when available.</div>
            ) : (
              <div className="recent-deliveries">
                {recent.slice(-12).map((ball, index) => (
                  <div className="delivery-row" key={ball.id || index}>
                    <span className="delivery-over">{ball.over_ball ?? "—"}</span>
                    <span className="delivery-description">
                      {ball.is_wicket ? "WICKET" :
                        ball.is_six ? "SIX" :
                        ball.is_four ? "FOUR" :
                        `${ball.runs?.total ?? 0} run${ball.runs?.total === 1 ? "" : "s"}`}
                      {ball.batter ? ` · ${ball.batter}` : ""}
                    </span>
                    <span className={`delivery-result ${ball.is_wicket ? "wicket-result" : ""}`}>
                      {ball.is_wicket ? "W" : ball.runs?.total ?? 0}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </section>
        </div>

        <aside className="arena-side-column">
          <section className="panel arena-panel">
            <div className="heading-with-icon"><Target size={18} className="accent-icon" /><h3>Prediction Arena</h3></div>
            <p className="insight-title">Your next call matters.</p>
            {predictionRound ? (
              <>
                <p className="muted-text">Predict the outcome of the next legal delivery · Innings {predictionRound.innings} · Ball {predictionRound.target_legal_ball}</p>
                <div className="prediction-options">
                  {predictionRound.options.map((option) => (
                    <button
                      key={option.code}
                      className={`choice-button ${predictionChoice === option.code ? "choice-selected" : ""}`}
                      disabled={predictionSubmitted || predictionBusy}
                      onClick={() => setPredictionChoice(option.code)}
                    >
                      <span>{option.label}</span>
                      {predictionChoice === option.code ? <Check size={18} /> : <ChevronRight size={18} />}
                    </button>
                  ))}
                </div>
                <button className="primary-button full-button" disabled={!predictionChoice || predictionBusy || predictionSubmitted} onClick={submitPrediction}>
                  {predictionBusy ? "Locking prediction..." : predictionSubmitted ? "Prediction locked" : "Lock prediction"}
                  <Zap size={16} />
                </button>
                {!user && <p className="fine-print">Sign in is required to submit a prediction.</p>}
              </>
            ) : (
              <div className="arena-message">
                <CalendarDays size={20} />
                <div>
                  <strong>{isLive ? "No open prediction round yet" : "Predictions open at match time"}</strong>
                  <p>{isLive ? "Waiting for the live match-state engine to open the next delivery round." : "Come back when the match starts to predict delivery outcomes."}</p>
                </div>
              </div>
            )}
            {predictionMessage && <p className="prediction-feedback">{predictionMessage}</p>}
          </section>

          <section className="panel arena-panel">
            <div className="heading-with-icon"><Trophy size={18} className="accent-icon" /><h3>Match Snapshot</h3></div>
            <div className="arena-stat-list">
              <div><span>Match status</span><strong>{fixture.status || match.status || "Scheduled"}</strong></div>
              <div><span>Deliveries received</span><strong>{details?.delivery_count ?? "—"}</strong></div>
              <div><span>Data validation</span><strong>{details?.validation?.is_valid === true ? "Verified" : details?.validation?.is_valid === false ? "Review" : "Pending"}</strong></div>
            </div>
            <p className="fine-print">Match data supplied by Sportmonks. AI commentary is generated from available verified match context.</p>
          </section>
        </aside>
      </div>
    </main>
  );
}


function DemoReplay({ user, onLoginRequest }) {
  const [sessionId] = useState(() => `ww-demo-${user?.id || "guest"}-${Date.now()}`);
  const [demo, setDemo] = useState(null);
  const [selectedChoice, setSelectedChoice] = useState("");
  const [pending, setPending] = useState(false);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [lastResult, setLastResult] = useState(null);
  const [demoPoints, setDemoPoints] = useState(0);
  const [aiInsight, setAiInsight] = useState(null);
  const [aiMessage, setAiMessage] = useState("Generating match intelligence...");
  const [aiLoading, setAiLoading] = useState(false);
  const [phase, setPhase] = useState("predict");
  const [countdown, setCountdown] = useState(10);

  const loadState = useCallback(async () => {
    const response = await fetch(`${API_BASE}/api/demo/state?session_id=${encodeURIComponent(sessionId)}`);
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Could not load demo state.");
    setDemo(data);
    return data;
  }, [sessionId]);

  const loadPoints = useCallback(async () => {
    if (!user?.id) { setDemoPoints(0); return; }
    try {
      const response = await fetch(`${API_BASE}/api/demo/points?session_id=${encodeURIComponent(sessionId)}&user_id=${user.id}`);
      const data = await response.json();
      if (response.ok) setDemoPoints(data.demo_points || 0);
    } catch (error) { console.error("Unable to load demo points:", error); }
  }, [sessionId, user?.id]);

  const loadAI = useCallback(async () => {
    setAiLoading(true);
    setAiMessage("Gemini is reading the match context...");
    try {
      const response = await fetch(`${API_BASE}/api/demo/intelligence?session_id=${encodeURIComponent(sessionId)}`);
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "AI insight is temporarily unavailable.");
      setAiInsight(data);
      setAiMessage(data.over_insight || data.delivery_clue
        ? "AI analysis generated from recorded match events."
        : "No AI insight is available for this delivery yet.");
    } catch (error) {
      setAiInsight(null);
      setAiMessage(error.message || "AI analysis is temporarily unavailable.");
    } finally { setAiLoading(false); }
  }, [sessionId]);

  useEffect(() => {
    let active = true;
    const initialise = async () => {
      try {
        const response = await fetch(`${API_BASE}/api/demo/start?session_id=${encodeURIComponent(sessionId)}`, { method: "POST" });
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Could not start demo match.");
        if (active) setDemo(data);
        await loadPoints();
        if (active) await loadAI();
      } catch (error) { if (active) setMessage(error.message || "Unable to start demo match."); }
    };
    initialise();
    return () => { active = false; };
  }, [sessionId, loadPoints, loadAI]);

  useEffect(() => { loadPoints(); }, [loadPoints]);

  const reveal = useCallback(async () => {
    if (busy || !pending) return;
    setBusy(true);
    setMessage("");
    try {
      const response = await fetch(`${API_BASE}/api/demo/next?session_id=${encodeURIComponent(sessionId)}`, { method: "POST" });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Could not reveal the next delivery.");
      setDemo(data.state);
      setLastResult(data.settled_predictions?.[0] || null);
      setPending(false);
      setPhase("result");
      await Promise.all([loadPoints(), loadAI()]);
    } catch (error) {
      setMessage(error.message || "Unable to reveal delivery.");
      setPending(false);
      setPhase("predict");
    } finally { setBusy(false); }
  }, [busy, pending, sessionId, loadPoints, loadAI]);

  useEffect(() => {
    if (phase !== "countdown") return undefined;
    if (countdown <= 0) { reveal(); return undefined; }
    const timer = window.setTimeout(() => setCountdown((value) => value - 1), 1000);
    return () => window.clearTimeout(timer);
  }, [phase, countdown, reveal]);

  const submit = async () => {
    if (!user) { onLoginRequest(); return; }
    if (!selectedChoice || busy || pending || !demo?.next_prediction_target) return;
    setBusy(true);
    setMessage("");
    try {
      const params = new URLSearchParams({ session_id: sessionId, user_id: String(user.id), choice: selectedChoice });
      const response = await fetch(`${API_BASE}/api/demo/predict?${params.toString()}`, { method: "POST" });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Prediction could not be submitted.");
      setPending(true);
      setCountdown(10);
      setPhase("countdown");
      setMessage("");
    } catch (error) { setMessage(error.message || "Prediction submission failed."); }
    finally { setBusy(false); }
  };

  const nextPrediction = () => {
    setPhase("predict");
    setLastResult(null);
    setSelectedChoice("");
    setMessage("");
  };

  const reset = async () => {
    if (busy) return;
    setBusy(true);
    try {
      const response = await fetch(`${API_BASE}/api/demo/reset?session_id=${encodeURIComponent(sessionId)}`, { method: "POST" });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Could not restart demo.");
      setDemo(data);
      setSelectedChoice(""); setPending(false); setLastResult(null); setPhase("predict");
      await loadAI();
      await loadPoints();
    } catch (error) { setMessage(error.message || "Unable to restart demo."); }
    finally { setBusy(false); }
  };

  const target = demo?.next_prediction_target;
  const scoreboard = demo?.scoreboard || [];
  const over = aiInsight?.over_insight;
  const clue = aiInsight?.delivery_clue;
  const options = [
    ["DOT", "Dot ball", "🧱"], ["RUNS", "1–3 runs", "🏃"],
    ["FOUR", "FOUR", "🚀"], ["SIX", "SIX", "💥"], ["WICKET", "WICKET", "🎯"]
  ];
  const initials = (name) => (name || "?").split(/\s+/).slice(0, 2).map((part) => part[0]).join("").toUpperCase();

  return (
    <main className="page-container demo-page demo-compact-page">
      <div className="demo-heading-row demo-heading-compact">
        <div><p className="eyebrow">WICKET WARS · INTERACTIVE EXPERIENCE</p><h1>Demo Match Arena</h1><p className="muted-text">Predict the next ball. Beat the reveal. Rule the pitch.</p></div>
        <span className="demo-mode-pill">HISTORICAL DEMO · NOT LIVE</span>
      </div>
      {message && <div className="demo-feedback">{message}</div>}
      {!demo ? <section className="panel demo-loading">Starting the demo replay...</section> : <>
        <section className="panel demo-match-banner demo-match-compact">
          <div className="demo-team-identity">
            <div className="demo-team-crest">
              {demo.match.home_team_data?.logo_url ? (
                <img src={demo.match.home_team_data.logo_url} alt={demo.match.home_team} />
              ) : initials(demo.match.home_team)}
            </div>
            <div className="demo-match-title">
              <span className="eyebrow">{demo.match.league} · {demo.match.venue}</span>
              <h2>{demo.match.home_team} <span>VS</span> {demo.match.away_team}</h2>
              <p className="muted-text">Recorded match · {demo.revealed_deliveries}/{demo.total_deliveries} deliveries</p>
            </div>
            <div className="demo-team-crest">
              {demo.match.away_team_data?.logo_url ? (
                <img src={demo.match.away_team_data.logo_url} alt={demo.match.away_team} />
              ) : initials(demo.match.away_team)}
            </div>
          </div>
          <div className="demo-points-card"><span>YOUR DEMO POINTS</span><strong>{demoPoints.toLocaleString("en-IN")}</strong></div>
        </section>

        <div className="demo-live-layout">
          <div className="demo-main-stack">
            <section className="panel demo-scoreboard-panel demo-scoreboard-compact">
              <div className="panel-heading"><div className="heading-with-icon"><Activity size={18} className="accent-icon"/><h3>Match scoreboard</h3></div><span className="demo-mode-pill">REPLAY</span></div>
              <div className="scoreboard-list demo-scoreboard-list">{scoreboard.map((inning) => <div className="scoreboard-row" key={inning.innings}><div><strong>{inning.innings === 1 ? demo.match.home_team : demo.match.away_team}</strong><span>Innings {inning.innings}</span></div><div className="scoreboard-score"><strong>{inning.runs}/{inning.wickets}</strong><span>{inning.overs} overs</span></div></div>)}</div>
              {demo.current_delivery && <div className="demo-last-ball demo-last-ball-compact"><span>LAST DELIVERY · {demo.current_delivery.over_ball}</span><strong>{demo.current_delivery.is_wicket ? "WICKET!" : demo.current_delivery.is_six ? "SIX!" : demo.current_delivery.is_four ? "FOUR!" : `${demo.current_delivery.runs.total} RUN${demo.current_delivery.runs.total === 1 ? "" : "S"}`}</strong><p>{demo.current_delivery.batter} · Bowler: {demo.current_delivery.bowler}</p></div>}
            </section>

            <section className="demo-game-stage demo-game-stage-compact panel">
              <div className="demo-stage-kicker"><Target size={17}/> THE NEXT BALL CHALLENGE</div>
              {phase === "countdown" ? <div className="demo-suspense-screen demo-suspense-compact">
                <div className="demo-suspense-emoji">🥁</div><p className="eyebrow">PREDICTION LOCKED</p><h2>OHHH… MOMENT OF TRUTH!</h2>
                <p>Your call is in. The bowler is ready. The stadium is holding its breath.</p>
                <div className="demo-countdown-ring"><strong>{countdown}</strong><span>SECONDS</span></div>
                <div className="demo-suspense-chants">“Dil thaam ke baitho, agla ball kuch bhi kar sakta hai!”</div>
                <p className="fine-print">Your prediction: <strong>{options.find(([code]) => code === selectedChoice)?.[1]}</strong></p>
              </div> : phase === "result" ? <div className={`demo-celebration ${lastResult?.is_correct ? "is-correct" : "is-wrong"}`}>
                <div className="demo-celebration-emoji">{lastResult?.is_correct ? "🏆🎉🥳" : "😅🏏💔"}</div>
                {lastResult?.is_correct ? <><p className="eyebrow">WHAT A CALL!</p><h2>JEETO! +10 POINTS</h2><p>You read that delivery perfectly. Absolute cricket brain!</p><div className="demo-award-points">+10 <span>DEMO POINTS</span></div></> : <><p className="eyebrow">OOPS… SO CLOSE!</p><h2>{lastResult ? "NOT THIS TIME!" : "BALL REVEALED!"}</h2><p>{lastResult ? "The bowler had other plans. Comeback loading!" : "Your next prediction is waiting. Get back in the game!"}</p></>}
                <div className="demo-result-detail"><span>Your call: <b>{lastResult?.choice || selectedChoice}</b></span><span>Actual: <b>{lastResult?.actual_outcome || "No prediction"}</b></span></div>
                <button className="primary-button demo-next-button" onClick={nextPrediction}>NEXT BALL <ArrowRight size={17}/></button>
              </div> : <>
                {target ? <>
                  <p className="demo-over-label">INNINGS {target.innings} · OVER/BALL {target.over_ball}</p>
                  <h2 className="demo-question">What happens on this ball?</h2>
                  <div className="demo-player-strip demo-player-strip-compact">
                    <DemoPlayerVisual
                      name={target.batter}
                      profile={target.batter_profile}
                      role="BATTER"
                      fallback={initials}
                    />
                    <div className="demo-versus">VS</div>
                    <DemoPlayerVisual
                      name={target.bowler}
                      profile={target.bowler_profile}
                      role="BOWLER"
                      fallback={initials}
                    />
                  </div>
                  <p className="demo-pick-label">MAKE YOUR CALL</p>
                  <div className="demo-choice-grid">{options.map(([code, label, emoji]) => <button key={code} className={`demo-choice-card ${selectedChoice === code ? "selected" : ""}`} disabled={busy} onClick={() => setSelectedChoice(code)}><span className="demo-choice-emoji">{emoji}</span><strong>{label}</strong>{selectedChoice === code && <Check size={18}/>}</button>)}</div>
                  <button className="primary-button demo-lock-button" disabled={!selectedChoice || busy} onClick={submit}>{busy ? "LOCKING YOUR CALL…" : !user ? "SIGN IN TO PLAY" : "LOCK IN MY PREDICTION"}<Zap size={17}/></button>
                  <p className="fine-print">One prediction per ball · Correct call earns 10 demo points</p>
                </> : <div className="arena-message">{demo.completed ? "That's the end of the replay. You've reached the final ball!" : "No upcoming legal delivery is available."}<button className="secondary-button" onClick={reset}>Restart demo</button></div>}
              </>}
            </section>
          </div>

          <aside className="demo-side-stack">
            <section className="panel demo-ai-panel demo-ai-compact demo-ai-showcase">
              <div className="demo-ai-showcase-top">
                <div className="demo-ai-brand">
                  <span className="demo-ai-pulse"><Brain size={20}/></span>
                  <div><span className="demo-ai-overline">WICKET WARS INTELLIGENCE</span><h3>AI Match Insight</h3></div>
                </div>
                <span className="demo-ai-live-tag"><i/> GEMINI POWERED</span>
              </div>
              <div className="demo-ai-marquee" aria-label="AI reads the game with you">
                <div className="demo-ai-marquee-track"><span>READ THE GAME</span><b>✦</b><span>SPOT THE MOMENT</span><b>✦</b><span>MAKE YOUR CALL</span><b>✦</b><span>READ THE GAME</span><b>✦</b><span>SPOT THE MOMENT</span><b>✦</b><span>MAKE YOUR CALL</span><b>✦</b></div>
              </div>
              {aiLoading && <div className="demo-ai-loading"><RefreshCw size={18} className="spin-icon"/><span>{aiMessage}</span></div>}
              {!aiLoading && over && <div className="demo-ai-feature">
                <span className="demo-ai-section-label">OVER STRATEGY</span>
                <h2>{over.title || "The story of this over"}</h2>
                <p className="demo-ai-summary">{over.summary}</p>
                {Array.isArray(over.key_observations) && over.key_observations.length > 0 && <div className="demo-ai-observations">{over.key_observations.map((item, i) => <div className="demo-ai-observation" key={i}><span>{String(i + 1).padStart(2, "0")}</span><p>{typeof item === "string" ? item : item.observation}</p></div>)}</div>}
                <div className="demo-ai-watch"><span>👀 WATCH FOR</span><p>{Array.isArray(over.what_to_watch) ? over.what_to_watch.join(" · ") : over.what_to_watch}</p></div>
              </div>}
              {!aiLoading && !over && <div className="demo-ai-feature demo-ai-empty"><span className="demo-ai-section-label">MATCH INTELLIGENCE</span><h2>Stay close to every moment.</h2><p className="demo-ai-summary">{aiMessage}</p></div>}
              {!aiLoading && clue && <div className="demo-ai-next-clue">
                <div className="demo-ai-clue-heading"><span className="demo-ai-section-label">NEXT BALL · X-RAY CLUE</span><span className="demo-ai-clue-pulse">UP NEXT</span></div>
                <h3>{clue.headline || "Read the next delivery"}</h3>
                <p>{clue.clue}</p>
                {Array.isArray(clue.supporting_evidence) && clue.supporting_evidence.length > 0 && <div className="demo-ai-evidence"><strong>THE EVIDENCE</strong><span>{clue.supporting_evidence.join(" · ")}</span></div>}
              </div>}
              <div className="demo-ai-footer">
                <button className="secondary-button demo-ai-refresh" onClick={loadAI} disabled={aiLoading}><RefreshCw size={14}/> Refresh insight</button>
                <p>AI interpretation of recorded match events. Predictions are not guaranteed outcomes.</p>
              </div>
            </section>
            <section className="panel demo-progress-panel demo-progress-compact"><div className="heading-with-icon"><Trophy size={18} className="accent-icon"/><h3>Replay progress</h3></div><div className="demo-progress-track"><span style={{width:`${demo.total_deliveries ? (demo.revealed_deliveries / demo.total_deliveries) * 100 : 0}%`}}/></div><p className="muted-text">{demo.remaining_deliveries} deliveries remaining</p><button className="secondary-button" onClick={reset} disabled={busy}><RefreshCw size={14}/> Restart demo</button></section>
          </aside>
        </div>
      </>}
    </main>
  );
}


function LiveMatchesPage({ onEnter, onDemoClick }) {
  const [matches, setMatches] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadMatches = useCallback(async () => {
    try {
      setLoading(true);
      setError("");
      const response = await fetch(`${API_BASE}/api/matches?days=30`);
      if (!response.ok) throw new Error("Unable to load matches from server.");
      const data = await response.json();
      setMatches((data.matches || []).map(formatFixture));
    } catch (err) {
      setError(err.message || "Something went wrong while loading matches.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { loadMatches(); }, [loadMatches]);

  const liveMatches = matches.filter((match) => match.category === "live");
  const upcomingMatches = matches.filter((match) => match.category === "upcoming");

  return (
    <main className="page-container feature-page">
      <div className="feature-page-heading">
        <p className="eyebrow">WICKET WARS · MATCH CENTRE</p>
        <h1>Live Matches</h1>
        <p className="muted-text">Follow matches happening now and explore verified upcoming fixtures.</p>
      </div>

      {error && (
        <div className="empty-live story-match-error" role="alert">
          <Activity size={22} />
          <div>
            <h3>Couldn't load match data</h3>
            <p>{error}</p>
            <button className="secondary-button" onClick={loadMatches}>
              <RefreshCw size={14} /> Retry
            </button>
          </div>
        </div>
      )}

      <section className="section-block live-page-section">
        <div className="section-heading">
          <div><p className="eyebrow">HAPPENING NOW</p><h2>Live Match Arenas</h2></div>
          <span className="section-count">{loading ? "LOADING" : `${liveMatches.length} LIVE`}</span>
        </div>
        {loading ? (
          <div className="empty-live">Loading live matches...</div>
        ) : liveMatches.length === 0 ? (
          <div className="empty-live">
            <div className="empty-icon"><Activity size={24} /></div>
            <div>
              <h3>No confirmed live matches right now</h3>
              <p>There are no matches in progress at the moment. Check the upcoming fixtures below or try the historical demo.</p>
              <button className="secondary-button" onClick={onDemoClick}>Play demo match <ArrowRight size={15} /></button>
            </div>
          </div>
        ) : (
          <div className="matches-grid">
            {liveMatches.map((match) => <MatchCard key={match.id} match={match} onEnter={onEnter} />)}
          </div>
        )}
      </section>

      <section className="section-block live-page-section">
        <div className="section-heading">
          <div><p className="eyebrow">COMING UP</p><h2>Upcoming Matches</h2></div>
          <span className="section-count">{loading ? "LOADING" : `${upcomingMatches.length} FIXTURES`}</span>
        </div>
        {loading ? (
          <div className="empty-live">Loading upcoming fixtures...</div>
        ) : upcomingMatches.length === 0 ? (
          <div className="empty-live">No upcoming fixtures found in the current schedule.</div>
        ) : (
          <div className="matches-grid">
            {upcomingMatches.map((match) => <MatchCard key={match.id} match={match} onEnter={onEnter} />)}
          </div>
        )}
      </section>

      <section className="panel feature-side-card live-page-info">
        <div className="heading-with-icon"><Activity className="accent-icon" /><h3>Live match centre</h3></div>
        <p className="muted-text">Match schedules and live status are supplied by Sportmonks. Select any fixture to open its match arena.</p>
        <span className="demo-data-note">LIVE DATA · SPORTMONKS</span>
      </section>
    </main>
  );
}

function SimplePage({ title, user, points = 0 }) {
  const [selectedTeam, setSelectedTeam] = useState("Perth Scorchers");
  const [challengeLocked, setChallengeLocked] = useState(false);
  const [claimed, setClaimed] = useState(false);
  const [notice, setNotice] = useState("");
  const [shareNotice, setShareNotice] = useState("");

  const shareUrl = window.location.origin;
  const shareMessage = user
    ? `I'm playing WICKET WARS — Predict. Compete. Rule the Pitch! I've earned ${Number(points || 0).toLocaleString("en-IN")} points. Join me: ${shareUrl}`
    : `Join me on WICKET WARS — Predict. Compete. Rule the Pitch! Make your cricket predictions, compete with fans and climb the leaderboard: ${shareUrl}`;

  const shareOnWhatsApp = () => {
    const url = `https://wa.me/?text=${encodeURIComponent(shareMessage)}`;
    window.open(url, "_blank", "noopener,noreferrer");
  };

  const shareForInstagram = async () => {
    setShareNotice("");
    try {
      if (navigator.share) {
        await navigator.share({
          title: "WICKET WARS",
          text: shareMessage,
          url: shareUrl,
        });
        setShareNotice("Share sheet opened. Choose Instagram to share your WICKET WARS achievement.");
        return;
      }

      await navigator.clipboard.writeText(shareMessage);
      setShareNotice("Your achievement text and WICKET WARS link are copied. Paste them into your Instagram Story, post or bio.");
    } catch (error) {
      if (error?.name !== "AbortError") {
        setShareNotice("Sharing isn't available in this browser. Copy the WICKET WARS link and share it on Instagram.");
      }
    }
  };

  const copyShareText = async () => {
    try {
      await navigator.clipboard.writeText(shareMessage);
      setShareNotice("WICKET WARS share message copied.");
    } catch {
      setShareNotice("Clipboard access is unavailable in this browser.");
    }
  };

  const samplePlayers = [
    { rank: 1, name: "BoundaryHunter", points: 4820, streak: "8 days", badge: "🔥" },
    { rank: 2, name: "CoverDrive99", points: 4510, streak: "6 days", badge: "⚡" },
    { rank: 3, name: "SpinWizard", points: 4275, streak: "5 days", badge: "🎯" },
    { rank: 4, name: "YorkerKing", points: 3980, streak: "4 days", badge: "🏏" },
    { rank: 5, name: "You", points: 0, streak: "0 days", badge: "⭐" },
  ];

  return (
    <main className="page-container feature-page">
      <div className="feature-page-heading">
        <p className="eyebrow">WICKET WARS · FAN ZONE</p>
        <h1>{title}</h1>
        <p className="muted-text">A preview of the fan competition experience. Sample entries are clearly marked as demo data.</p>
      </div>

      {title === "Challenges" && (
        <div className="feature-page-grid">
          <section className="panel feature-hero-card">
            <div className="panel-heading"><div className="heading-with-icon"><Zap className="accent-icon"/><h3>Featured Match Challenge</h3></div><span className="reward-pill">+250 PTS</span></div>
            <span className="eyebrow">BBL · FAN PREDICTION</span>
            <h2>Who takes the opening match?</h2>
            <p className="muted-text">Back your team before the first ball. This is a sample challenge for the product demo.</p>
            <div className="challenge-team-options">
              {["Perth Scorchers", "Melbourne Renegades"].map((team) => (
                <button key={team} className={`choice-button ${selectedTeam === team ? "choice-selected" : ""}`} onClick={() => { setSelectedTeam(team); setChallengeLocked(false); setNotice(""); }}>
                  <span>{team}</span>{selectedTeam === team ? <Check size={18}/> : <ChevronRight size={18}/>}
                </button>
              ))}
            </div>
            <button className="primary-button full-button" disabled={challengeLocked} onClick={() => { setChallengeLocked(true); setNotice(`Demo prediction locked: ${selectedTeam}. No real points or contest entry are awarded.`); }}> {challengeLocked ? "PREDICTION LOCKED" : "LOCK MY PREDICTION"} <Zap size={16}/></button>
            {notice && <p className="feature-notice">{notice}</p>}
          </section>
          <section className="panel feature-side-card"><div className="heading-with-icon"><Target className="accent-icon"/><h3>Challenge rules</h3></div><ul className="feature-list"><li>Choose your team before the match starts</li><li>Correct calls earn points in the full experience</li><li>Streaks reward consistent match participation</li></ul><span className="demo-data-note">INTERACTIVE PREVIEW · SAMPLE CHALLENGE</span></section>
        </div>
      )}

      {title === "Leaderboard" && (
        <section className="panel leaderboard-panel">
          <div className="panel-heading"><div className="heading-with-icon"><Trophy className="accent-icon"/><h3>Top fans this week</h3></div><span className="demo-data-note">SAMPLE DATA</span></div>
          <div className="leaderboard-table">
            {samplePlayers.map((player) => <div className={`leaderboard-row ${player.name === "You" ? "leaderboard-you" : ""}`} key={player.rank}><span className="leaderboard-rank">{player.rank === 1 ? "🥇" : player.rank === 2 ? "🥈" : player.rank === 3 ? "🥉" : `#${player.rank}`}</span><span className="leaderboard-player"><b>{player.badge} {player.name}</b><small>{player.streak} streak</small></span><strong>{player.points.toLocaleString("en-IN")} <small>PTS</small></strong></div>)}
          </div>
          <p className="fine-print">Illustrative leaderboard only. These are not real users or live rankings.</p>
        </section>
      )}

      {title === "Rewards" && (
        <div className="feature-page-grid">
          <section className="panel rewards-card">
            <div className="panel-heading"><div className="heading-with-icon"><Flame className="accent-icon"/><h3>Daily streak check-in</h3></div><span className="reward-pill">+10 PTS</span></div>
            <div className={`streak-visual ${claimed ? "is-claimed" : ""}`} aria-live="polite"><Flame className="streak-flame" size={52}/><strong>{claimed ? "1 DAY" : "0 DAYS"}</strong><span>{claimed ? "Your demo streak is active" : "Your next streak starts here"}</span>{claimed && <span className="streak-fire-caption"><Sparkles size={14}/> STREAK IGNITED</span>}</div>
            <button className="primary-button full-button" disabled={claimed} onClick={() => { setClaimed(true); setNotice("Daily check-in claimed in this preview. It resets when you refresh the page."); }}>{claimed ? "CHECKED IN ✓" : "CLAIM DAILY CHECK-IN"}</button>
            {notice && <p className="feature-notice">{notice}</p>}
            <p className="fine-print">Preview interaction only. Streak and points are not saved to your account.</p>
          </section>
          <section className="panel feature-side-card"><div className="heading-with-icon"><Gift className="accent-icon"/><h3>Fan rewards</h3></div><div className="reward-item"><span>🏏</span><div><b>Match Day Starter</b><small>Make your first 5 predictions</small></div><span className="reward-status">LOCKED</span></div><div className="reward-item"><span>🔥</span><div><b>On a Roll</b><small>Build a 5-day streak</small></div><span className="reward-status">LOCKED</span></div><div className="reward-item"><span>🏆</span><div><b>Pitch Master</b><small>Earn 1,000 prediction points</small></div><span className="reward-status">LOCKED</span></div><span className="demo-data-note">REWARD SYSTEM PREVIEW</span></section>
          <section className="panel social-share-card">
            <div className="panel-heading">
              <div className="heading-with-icon"><Share2 className="accent-icon"/><h3>Share your WICKET WARS journey</h3></div>
              <span className="demo-data-note">SPREAD THE WORD</span>
            </div>
            <div className="share-achievement">
              <div className="share-achievement-mark"><Trophy size={25}/></div>
              <div>
                <span className="eyebrow">{user ? "YOUR CURRENT SCORE" : "JOIN THE FAN ZONE"}</span>
                <strong>{user ? `${Number(points || 0).toLocaleString("en-IN")} PTS` : "Your next big win starts here"}</strong>
                <p>{user ? "Share your points and challenge friends to beat your score." : "Sign in and start making predictions to build your score."}</p>
              </div>
            </div>
            <div className="social-share-actions">
              <button className="share-action-button whatsapp-share" onClick={shareOnWhatsApp}>
                <MessageCircle size={18}/> Share on WhatsApp
              </button>
              <button className="share-action-button instagram-share" onClick={shareForInstagram}>
                <Camera size={18}/> Share to Instagram
              </button>
              <button className="share-copy-button" onClick={copyShareText} aria-label="Copy share message">
                <Copy size={17}/> Copy message
              </button>
            </div>
            {shareNotice && <p className="feature-notice share-feedback" role="status">{shareNotice}</p>}
            <p className="fine-print">WhatsApp opens with a ready-to-send invite. Instagram uses your device's share sheet when available; otherwise copy the message into your Story or post.</p>
          </section>
        </div>
      )}

      {title === "Live Matches" && <section className="panel feature-side-card"><div className="heading-with-icon"><Activity className="accent-icon"/><h3>Live match centre</h3></div><h2>Match data updates automatically</h2><p className="muted-text">When Sportmonks confirms a live fixture, it appears in the Home match centre with its own scoreboard, prediction arena and AI match intelligence.</p><span className="demo-data-note">LIVE DATA · SPORTMONKS</span></section>}
    </main>
  );
}

export default function App() {
  const [theme, setTheme] = useState("dark");
  const [active, setActive] = useState("Home");
  const [selectedMatch, setSelectedMatch] = useState(null);
  const [user, setUser] = useState(() => {
    try { return JSON.parse(localStorage.getItem("wicketWarsUser") || "null"); }
    catch { return null; }
  });
  const [token, setToken] = useState(() => localStorage.getItem("wicketWarsToken") || "");
  const [points, setPoints] = useState(0);
  const [accountOpen, setAccountOpen] = useState(false);

  const refreshPoints = useCallback(async () => {
    if (!user?.id) { setPoints(0); return; }
    try {
      if (!token) return;
      const response = await fetch(`${API_BASE}/api/users/${user.id}/points`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!response.ok) return;
      const data = await response.json();
      setPoints(data.points || 0);
    } catch (error) {
      console.error("Unable to refresh points:", error);
    }
  }, [user?.id, token]);

  useEffect(() => {
    if (user && token) {
      localStorage.setItem("wicketWarsUser", JSON.stringify(user));
      localStorage.setItem("wicketWarsToken", token);
    } else {
      localStorage.removeItem("wicketWarsUser");
      localStorage.removeItem("wicketWarsToken");
    }
    refreshPoints();
  }, [user, token, refreshPoints]);

  useEffect(() => {
    if (!user) return undefined;
    const timer = window.setInterval(refreshPoints, 15000);
    return () => window.clearInterval(timer);
  }, [user, refreshPoints]);

  const enterMatch = (match) => {
    setSelectedMatch(match);
    setActive("Live Matches");
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const goToSection = (item) => {
    setActive(item);
    setSelectedMatch(null);
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  return (
    <div className={`app ${theme}`}>
      <Header
        theme={theme}
        setTheme={setTheme}
        active={active}
        setActive={goToSection}
        user={user}
        points={points}
        onAccountClick={() => setAccountOpen(true)}
      />
      {selectedMatch ? (
        <MatchDetail
          match={selectedMatch}
          user={user}
          token={token}
          onLoginRequest={() => setAccountOpen(true)}
          onPointsUpdated={refreshPoints}
          onBack={() => {
            setSelectedMatch(null);
            setActive("Home");
          }}
        />
      ) : active === "Home" ? (
        <HomeDashboard onEnter={enterMatch} onDemoClick={() => goToSection("Demo Match")} />
      ) : active === "Live Matches" ? (
        <LiveMatchesPage
          onEnter={enterMatch}
          onDemoClick={() => goToSection("Demo Match")}
        />
      ) : active === "Demo Match" ? (
        <DemoReplay user={user} onLoginRequest={() => setAccountOpen(true)} />
      ) : (
        <SimplePage title={active} user={user} points={points} />
      )}
      {accountOpen && (
        <AuthPanel
          user={user}
          onClose={() => setAccountOpen(false)}
          onAuthenticated={(authenticatedUser, accessToken) => {
            setUser(authenticatedUser);
            setToken(accessToken || "");
          }}
          onLogout={() => {
            setUser(null);
            setToken("");
            setPoints(0);
            setAccountOpen(false);
          }}
        />
      )}
      <footer className="footer">
        <Brand />
        <span>Made for fans who know the game. © 2026 WICKET WARS</span>
      </footer>
    </div>
  );
}
