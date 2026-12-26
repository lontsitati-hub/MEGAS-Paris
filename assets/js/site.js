(() => {
  const toggle = document.querySelector('.nav-toggle');
  const nav = document.querySelector('#main-nav');
  if (toggle && nav) {
    toggle.addEventListener('click', () => {
      const open = toggle.getAttribute('aria-expanded') === 'true';
      toggle.setAttribute('aria-expanded', String(!open));
      toggle.setAttribute('aria-label', open ? 'Ouvrir le menu' : 'Fermer le menu');
      nav.classList.toggle('is-open', !open);
    });

    nav.addEventListener('click', event => {
      if (event.target.closest('a')) {
        nav.classList.remove('is-open');
        toggle.setAttribute('aria-expanded', 'false');
        toggle.setAttribute('aria-label', 'Ouvrir le menu');
      }
    });
  }

  const dailyList = document.querySelector('#daily-predictions-list');
  const dailyStatus = document.querySelector('#daily-predictions-status');
  if (dailyList && dailyStatus) loadDailyPredictions(dailyList, dailyStatus);

  if (document.querySelector('[data-partner-link]')) loadPartnerLinks();

  const fixtureList = document.querySelector('#fixtures-list');
  const fixtureStatus = document.querySelector('#fixtures-status');
  const fixtureDate = document.querySelector('#fixture-date');
  if (fixtureList && fixtureStatus) {
    const today = new Date().toISOString().slice(0, 10);
    const lastAllowedDate = new Date(Date.now() + 30 * 24 * 60 * 60 * 1000).toISOString().slice(0, 10);
    if (fixtureDate) {
      fixtureDate.min = today;
      fixtureDate.max = lastAllowedDate;
      fixtureDate.value = today;
      fixtureDate.addEventListener('change', () => {
        if (fixtureDate.value) loadFixtures(fixtureList, fixtureStatus, fixtureDate.value);
      });
    }
    loadFixtures(fixtureList, fixtureStatus, today);
  }

  const chatForm = document.querySelector('#bot-chat-form');
  if (chatForm) setupBotChat(chatForm);

  async function loadDailyPredictions(list, status) {
    try {
      const response = await fetch('/api/predictions/daily', {
        headers: { Accept: 'application/json' },
        cache: 'no-store'
      });
      const data = await response.json();
      if (!response.ok || !Array.isArray(data.predictions)) throw new Error('analyse indisponible');
      status.textContent = '';
      document.dispatchEvent(new CustomEvent('mega:daily-predictions-loaded', { detail: data }));
      if (data.predictions.length === 0) {
        const empty = document.createElement('p');
        empty.className = 'prediction-empty';
        empty.textContent = data.message || 'Aucune analyse vérifiée n’est disponible pour le moment.';
        list.replaceChildren(empty);
        return;
      }
      list.replaceChildren(...data.predictions.map(createPredictionCard));
    } catch (_error) {
      status.textContent = 'L’analyse automatique est momentanément indisponible. Aucun match ni pronostic fictif n’est affiché.';
      const empty = document.createElement('p');
      empty.className = 'prediction-empty';
      empty.textContent = 'Les sources sportives ou le moteur d’analyse principal ne répondent pas pour le moment.';
      list.replaceChildren(empty);
    }
  }

  async function loadFixtures(list, status, date) {
    status.textContent = 'Chargement des rencontres…';
    try {
      const response = await fetch(`/api/sports/today?date=${encodeURIComponent(date)}`, {
        headers: { Accept: 'application/json' },
        cache: 'no-store'
      });
      const data = await response.json();
      if (!response.ok || !Array.isArray(data.fixtures)) throw new Error('flux indisponible');
      status.textContent = `Données du ${date} via ${data.source} · ${new Date(data.fetched_at).toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' })}`;
      if (data.fixtures.length === 0) {
        const empty = document.createElement('p');
        empty.className = 'fixtures-empty';
        empty.textContent = 'Aucune rencontre n’est retournée par la source pour cette date.';
        list.replaceChildren(empty);
        return;
      }
      list.replaceChildren(...data.fixtures.map(createFixtureCard));
    } catch (_error) {
      status.textContent = 'Le flux sportif n’est pas disponible pour le moment. Aucun match fictif n’est affiché.';
      list.replaceChildren();
    }
  }

  async function loadPartnerLinks() {
    const buttons = [...document.querySelectorAll('[data-partner-link]')];
    const disable = link => {
      link.removeAttribute('href');
      link.setAttribute('aria-disabled', 'true');
      link.setAttribute('tabindex', '-1');
    };
    try {
      const response = await fetch('/api/partners', {
        headers: { Accept: 'application/json' },
        cache: 'no-store'
      });
      const data = await response.json();
      if (!response.ok || !data.partners || typeof data.partners !== 'object') throw new Error('liens indisponibles');
      for (const link of buttons) {
        const value = data.partners[link.dataset.partnerLink];
        try {
          const url = new URL(value);
          if (url.protocol !== 'https:' || !url.hostname) throw new Error('URL invalide');
          link.href = url.href;
          link.rel = 'sponsored nofollow';
          link.removeAttribute('aria-disabled');
          link.removeAttribute('tabindex');
        } catch (_error) {
          disable(link);
        }
      }
    } catch (_error) {
      buttons.forEach(disable);
    }
  }

  function createPredictionCard(item) {
    const fixture = item.fixture || {};
    const analysis = item.analysis || {};
    const card = document.createElement('article');
    card.className = 'prediction-card';

    const head = document.createElement('div');
    head.className = 'prediction-card-head';
    const competitionLabel = [fixture.competition, fixture.country].filter(Boolean).join(' · ');
    if (competitionLabel || fixture.country_flag) {
      const competition = document.createElement('div');
      competition.className = 'prediction-competition';
      appendCrest(competition, fixture.country_flag, `Drapeau ${fixture.country || ''}`, 'prediction-flag');
      if (competitionLabel) {
        const competitionName = document.createElement('p');
        competitionName.textContent = competitionLabel;
        competition.append(competitionName);
      }
      head.append(competition);
    }
    const date = fixture.kickoff_utc ? new Date(fixture.kickoff_utc) : null;
    if (date && !Number.isNaN(date.valueOf())) {
      const kickoff = document.createElement('time');
      kickoff.className = 'prediction-kickoff';
      kickoff.dateTime = date.toISOString();
      kickoff.textContent = date.toLocaleString('fr-FR', { dateStyle: 'medium', timeStyle: 'short' });
      head.append(kickoff);
    }

    const teams = document.createElement('div');
    teams.className = 'prediction-teams';
    teams.append(
      createPredictionTeam(fixture.home_team, fixture.home_team_crest, 'home'),
      Object.assign(document.createElement('span'), { className: 'prediction-versus', textContent: '—' }),
      createPredictionTeam(fixture.away_team, fixture.away_team_crest, 'away')
    );

    const outcome = document.createElement('div');
    outcome.className = 'prediction-outcome';
    const badge = document.createElement('span');
    badge.className = `prediction-badge${analysis.prediction === 'INCONCLUSIVE' ? ' prediction-badge--uncertain' : ''}`;
    const outcomeLabels = { '1': '1 · victoire à domicile', N: 'N · match nul', '2': '2 · victoire à l’extérieur', INCONCLUSIVE: 'Analyse indéterminée' };
    badge.textContent = outcomeLabels[analysis.prediction] || 'Analyse indisponible';
    outcome.append(badge);
    appendMarketBadges(outcome, analysis.markets);
    const summary = document.createElement('p');
    summary.className = 'prediction-summary';
    summary.textContent = analysis.summary || '';
    if (head.childElementCount) card.append(head);
    card.append(teams, outcome, summary);
    if (item.second_analysis) {
      const second = item.second_analysis;
      const details = document.createElement('details');
      details.className = 'prediction-second-analysis';
      const title = document.createElement('summary');
      title.textContent = 'Deuxième analyse · OpenRouter';
      const secondOutcome = document.createElement('p');
      secondOutcome.className = 'prediction-second-outcome';
      const labels = { '1': '1 · domicile', N: 'N · nul', '2': '2 · extérieur', INCONCLUSIVE: 'Indéterminée' };
      secondOutcome.textContent = labels[second.prediction] || 'Analyse indisponible';
      const secondMarkets = document.createElement('div');
      secondMarkets.className = 'prediction-outcome';
      appendMarketBadges(secondMarkets, second.markets);
      details.append(title, secondOutcome, secondMarkets);
      card.append(details);
    }
    if (item.third_analysis) {
      const third = item.third_analysis;
      const details = document.createElement('details');
      details.className = 'prediction-second-analysis';
      const title = document.createElement('summary');
      title.textContent = 'Troisième analyse · Groq';
      const thirdOutcome = document.createElement('p');
      thirdOutcome.className = 'prediction-second-outcome';
      const labels = { '1': '1 · domicile', N: 'N · nul', '2': '2 · extérieur', INCONCLUSIVE: 'Indéterminée' };
      thirdOutcome.textContent = labels[third.prediction] || 'Analyse indisponible';
      const thirdMarkets = document.createElement('div');
      thirdMarkets.className = 'prediction-outcome';
      appendMarketBadges(thirdMarkets, third.markets);
      const thirdSummary = document.createElement('p');
      thirdSummary.className = 'prediction-summary';
      thirdSummary.textContent = third.summary || '';
      details.append(title, thirdOutcome, thirdMarkets, thirdSummary);
      card.append(details);
    }
    return card;
  }

  function appendMarketBadges(container, markets) {
    const labels = {
      goals_total: { OVER_2_5: 'Plus de 2,5 buts', UNDER_2_5: 'Moins de 2,5 buts' },
      both_teams_score: { YES: 'Les deux marquent · oui', NO: 'Les deux marquent · non' }
    };
    for (const [market, outcomes] of Object.entries(labels)) {
      const value = markets?.[market];
      const badge = document.createElement('span');
      badge.className = `prediction-badge prediction-market-badge${value === 'INCONCLUSIVE' ? ' prediction-badge--uncertain' : ''}`;
      badge.textContent = outcomes[value] || (value === 'INCONCLUSIVE' ? `${market === 'goals_total' ? 'Buts' : 'Les deux marquent'} · indéterminé` : '');
      if (badge.textContent) container.append(badge);
    }
  }

  function createPredictionTeam(name, crest, side) {
    const team = document.createElement('div');
    team.className = `prediction-team prediction-team--${side}`;
    appendCrest(team, crest, `Écusson ${name || 'club'}`, 'team-crest');
    const label = document.createElement('strong');
    label.textContent = name || 'Équipe';
    team.append(label);
    return team;
  }

  function createFixtureCard(fixture) {
    const card = document.createElement('article');
    card.className = 'fixture-card';
    const competition = document.createElement('div');
    competition.className = 'fixture-competition-row';
    appendCrest(competition, fixture.country_flag, `Drapeau ${fixture.country || ''}`, 'prediction-flag');
    const competitionName = document.createElement('p');
    competitionName.className = 'fixture-competition';
    competitionName.textContent = [fixture.competition, fixture.country].filter(Boolean).join(' · ') || 'Compétition';
    competition.append(competitionName);

    const teams = document.createElement('div');
    teams.className = 'fixture-teams';
    const home = createPredictionTeam(fixture.home_team, fixture.home_team_crest, 'home');
    const versus = document.createElement('span');
    versus.className = 'fixture-versus';
    versus.textContent = fixture.home_score !== null && fixture.away_score !== null
      ? `${fixture.home_score} – ${fixture.away_score}`
      : '—';
    const away = createPredictionTeam(fixture.away_team, fixture.away_team_crest, 'away');
    teams.append(home, versus, away);

    const details = document.createElement('p');
    details.className = 'fixture-details';
    const date = fixture.kickoff_utc ? new Date(fixture.kickoff_utc) : null;
    const localTime = date && !Number.isNaN(date.valueOf())
      ? date.toLocaleString('fr-FR', { dateStyle: 'medium', timeStyle: 'short' })
      : 'Horaire non communiqué';
    details.textContent = `${localTime} · ${fixture.status || 'Statut non communiqué'}`;
    card.append(competition, teams, details);
    return card;
  }

  function appendCrest(parent, source, alt, className) {
    if (typeof source !== 'string' || !source) return;
    try {
      const url = new URL(source);
      if (url.protocol !== 'https:' || url.hostname !== 'crests.football-data.org') return;
      const image = document.createElement('img');
      image.className = className;
      image.src = url.href;
      image.alt = alt;
      image.loading = 'lazy';
      image.referrerPolicy = 'no-referrer';
      image.addEventListener('error', () => image.remove(), { once: true });
      parent.append(image);
    } catch (_error) {
      return;
    }
  }

  function setupBotChat(form) {
    const input = form.querySelector('#bot-chat-input');
    const messages = document.querySelector('#bot-chat-messages');
    const status = document.querySelector('#bot-chat-status');
    const submit = form.querySelector('button[type="submit"]');
    if (!input || !messages || !status || !submit) return;

    document.querySelectorAll('[data-bot-prompt]').forEach(button => {
      button.addEventListener('click', () => {
        input.value = button.getAttribute('data-bot-prompt') || '';
        input.focus();
      });
    });

    form.addEventListener('submit', async event => {
      event.preventDefault();
      const message = input.value.trim();
      if (!message || message.length > 1500) return;
      appendMessage(messages, 'user', message);
      input.value = '';
      input.focus();
      status.textContent = 'MEGA BOT prépare sa réponse…';
      submit.disabled = true;
      try {
        const response = await fetch('/api/bot/chat', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
          body: JSON.stringify({ message })
        });
        const data = await response.json();
        if (!response.ok || typeof data.text !== 'string') throw new Error('réponse indisponible');
        appendMessage(messages, 'assistant', data.text);
        status.textContent = '';
      } catch (_error) {
        appendMessage(messages, 'assistant', 'Je ne peux pas répondre pour le moment. Réessayez plus tard.');
        status.textContent = 'Le service conversationnel est momentanément indisponible.';
      } finally {
        submit.disabled = false;
      }
    });
  }

  function appendMessage(container, role, text) {
    const article = document.createElement('article');
    article.className = `bot-message bot-message--${role}`;
    const paragraph = document.createElement('p');
    paragraph.textContent = text;
    article.append(paragraph);
    container.append(article);
    article.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
  }
})();
