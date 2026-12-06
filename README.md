# 🏏 WICKET WARS

### Your Cricket Companion --- Predict It. Nail It. Own It!

**WICKET WARS** is an AI-powered cricket companion designed to make
following cricket more interactive and engaging. It brings match
information, AI-generated insights, and fan predictions together in one
place --- so fans can do more than just watch the scoreboard.

```{=html}
<p align="center">
```
`<a href="https://wicket-wars.vercel.app">`{=html}`<strong>`{=html}🚀
Open WICKET WARS`</strong>`{=html}`</a>`{=html}
```{=html}
</p>
```

------------------------------------------------------------------------

## 🎯 The Problem

Watching an exciting cricket match alone can mean missing the shared
experience of discussing every ball, making predictions, and reacting to
unexpected moments. Live scores tell fans what happened, but there is
room to make the experience more interactive and contextual.

## 💡 The Solution

WICKET WARS acts as a cricket companion for fans. Users can explore
available live and upcoming fixtures, follow match information, discover
AI-powered match insights, and test their cricket knowledge through
predictions.

## ✨ Key Features

-   **Live Matches** --- Browse available live and upcoming cricket
    fixtures.
-   **Match Arena** --- Explore match information, scoreboard details,
    player information, and recent deliveries.
-   **AI Match Intelligence** --- Get contextual, AI-generated cricket
    insights powered by Google Gemini.
-   **Interactive Predictions** --- Make predictions around match events
    and engage more actively with the game.
-   **Demo Match** --- Explore the experience through a historical match
    replay when a live fixture is unavailable.

> Feature availability and the information shown depend on the match
> data available from the connected provider.

## 🧱 System Architecture

``` mermaid
flowchart TD
    U[Cricket Fan] --> FE[React + Vite Frontend]
    FE <-->|HTTP / REST API| BE[FastAPI Backend]

    BE <--> DB[(MySQL)]
    BE <--> R[(Redis Cache)]

    BE <-->|Fixture and match data| SM[Sportmonks Cricket API]
    BE <-->|AI insight generation| GM[Google Gemini]

    FE --> UI[Live Matches · Match Arena · Insights · Predictions]
```

### Request and data flow

1.  The user interacts with the React frontend.
2.  The frontend communicates with the FastAPI backend through REST API
    endpoints.
3.  The backend retrieves available cricket information through the
    Sportmonks integration.
4.  The AI service uses Google Gemini to generate match-related insights
    from the information supplied to it.
5.  MySQL is used for persistent relational data, while Redis is used
    for in-memory caching.
6.  The backend returns the required response to the frontend for
    display.

*This is a high-level view of the application. Individual requests may
use only the services relevant to that operation.*

## 🛠️ Technology Stack

  Layer                 Technology
  --------------------- ------------------------
  Frontend              React.js, Vite
  Backend               Python, FastAPI
  Cricket data          Sportmonks Cricket API
  AI integration        Google Gemini
  Relational database   MySQL
  In-memory cache       Redis
  Frontend deployment   Vercel
  Backend deployment    Render
  Version control       Git, GitHub

## 🌐 Live Deployment

  --------------------------------------------------------------------------------------------------
  Component                           Link
  ----------------------------------- --------------------------------------------------------------
  Web application                     [wicket-wars.vercel.app](https://wicket-wars.vercel.app)

  Backend service                     [wicket-wars.onrender.com](https://wicket-wars.onrender.com)
  --------------------------------------------------------------------------------------------------

## ▶️ Running Locally

The project has separate frontend and backend components. Clone the
repository:

``` bash
git clone https://github.com/akshay321-x/wicket-wars.git
cd wicket-wars
```

### Frontend

From the frontend project directory:

``` bash
npm install
```

Create a local environment file and configure the backend URL:

``` env
VITE_API_BASE_URL=http://localhost:8000
```

Start the development server:

``` bash
npm run dev
```

### Backend

From the backend project directory, create and activate a Python virtual
environment, install the dependencies listed by the project, and
configure the credentials required by the application.

``` bash
python -m venv .venv
```

Windows PowerShell:

``` powershell
.venv\Scripts\Activate.ps1
```

macOS / Linux:

``` bash
source .venv/bin/activate
```

Configure the Sportmonks API token, Google Gemini credentials, MySQL
connection, and Redis connection using the environment variable names
expected by the backend configuration. Do not commit API keys,
passwords, or other secrets.

Start the FastAPI application using the entry point configured in the
repository. For example, if the application module is `main.py`:

``` bash
uvicorn main:app --reload
```

The exact working directories, dependency installation command, and ASGI
module should be checked against the repository's current folder
structure and configuration.

## 🔐 Environment and Security

-   Keep API tokens, database credentials, and AI provider keys in
    environment variables.
-   Do not commit `.env` files or secrets to GitHub.
-   Use separate development and production credentials.
-   Restrict access to production database and cache services.

## 🚀 Future Scope

-   More detailed, match-aware AI insights.
-   Richer fan prediction and engagement experiences.
-   Improved match-context and data-provider coverage.
-   Further refinement of the experience for different types of cricket
    fans.

## 👨‍💻 Project

Built as an exploration of AI-powered fan engagement --- bringing match
data, contextual insights, and interactive predictions into one cricket
experience.

**WICKET WARS --- Your companion for every cricket moment.**

------------------------------------------------------------------------

### Links

-   **Live app:** https://wicket-wars.vercel.app
-   **Backend:** https://wicket-wars.onrender.com
-   **Repository:** https://github.com/akshay321-x/wicket-wars
