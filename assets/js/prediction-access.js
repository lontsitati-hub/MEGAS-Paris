(() => {
  const panel = document.querySelector('#prediction-access');
  const moreButton = document.querySelector('#show-more-predictions');
  const form = document.querySelector('#prediction-access-form');
  const imageInput = document.querySelector('#prediction-proof-image');
  const status = document.querySelector('#prediction-access-status');
  const submit = form?.querySelector('button[type="submit"]');
  if (!panel || !moreButton || !form || !imageInput || !status || !submit) return;

  const maxFileBytes = 10 * 1024 * 1024;
  const allowedTypes = new Set(['image/jpeg', 'image/png', 'image/webp']);

  document.addEventListener('mega:daily-predictions-loaded', event => {
    const data = event.detail || {};
    const lockedCount = Number(data.locked_count) || 0;
    panel.hidden = true;
    moreButton.hidden = lockedCount <= 0 || data.access_unlocked === true;
    moreButton.setAttribute('aria-expanded', 'false');
  });

  moreButton.addEventListener('click', () => {
    panel.hidden = false;
    moreButton.hidden = true;
    moreButton.setAttribute('aria-expanded', 'true');
    panel.querySelector('h3')?.focus({ preventScroll: true });
    panel.scrollIntoView({ block: 'start' });
  });

  form.addEventListener('submit', async event => {
    event.preventDefault();
    let imageFile = imageInput.files?.[0] || null;
    if (!imageFile) {
      status.textContent = 'Choisissez une capture d’écran au format PNG, JPG ou WebP.';
      return;
    }
    if (!allowedTypes.has(imageFile.type) || imageFile.size > maxFileBytes) {
      status.textContent = 'Formats acceptés : PNG, JPG ou WebP, jusqu’à 10 Mo.';
      imageInput.value = '';
      imageFile = null;
      return;
    }
    if (!window.Tesseract || typeof window.Tesseract.createWorker !== 'function') {
      status.textContent = 'Le module OCR local n’a pas pu se charger. Réessayez plus tard.';
      imageInput.value = '';
      imageFile = null;
      return;
    }

    submit.disabled = true;
    status.textContent = 'Lecture de la capture sur votre appareil…';
    let worker = null;
    let unlockSucceeded = false;
    try {
      worker = await window.Tesseract.createWorker('eng', 1, {
        workerPath: '/assets/vendor/tesseract/v6.0.1/worker.min.js',
        corePath: '/assets/vendor/tesseract/v6.0.1',
        langPath: '/assets/vendor/tesseract/v6.0.1',
        gzip: true,
        workerBlobURL: true,
        logger: message => {
          if (message.status === 'recognizing text' && Number.isFinite(message.progress)) {
            status.textContent = `Lecture locale de la capture… ${Math.round(message.progress * 100)} %`;
          }
        }
      });
      const result = await worker.recognize(imageFile);
      const evidence = detectPartnerAndCode(result?.data?.text || '');
      if (!evidence) {
        status.textContent = 'La capture doit montrer 1xBet ou Melbet ainsi que le code LTAR1. Ce contrôle ne confirme pas une inscription réelle.';
        return;
      }

      status.textContent = 'Marque et code reconnus. Déverrouillage des analyses du jour…';
      const response = await fetch('/api/predictions/unlock', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
        cache: 'no-store',
        credentials: 'same-origin',
        body: JSON.stringify(evidence)
      });
      const payload = await response.json();
      if (response.status === 429) {
        status.textContent = 'Trop de vérifications ont été tentées. Réessayez plus tard.';
        return;
      }
      if (!response.ok || payload.unlocked !== true) throw new Error('déverrouillage indisponible');
      status.textContent = 'Les autres analyses du jour sont débloquées sur ce navigateur.';
      unlockSucceeded = true;
    } catch (_error) {
      status.textContent = 'Le contrôle OCR ou le déverrouillage a échoué. Aucun fichier n’a été conservé; réessayez.';
    } finally {
      if (worker) {
        try {
          await worker.terminate();
        } catch (_error) {
          // La capture reste uniquement en mémoire pendant le traitement du navigateur.
        }
      }
      imageInput.value = '';
      imageFile = null;
      submit.disabled = false;
      if (unlockSucceeded) window.location.reload();
    }
  });

  function detectPartnerAndCode(text) {
    const normalized = String(text)
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '')
      .toUpperCase()
      .replace(/[^A-Z0-9]/g, '');
    const brand = normalized.includes('1XBET') || normalized.includes('IXBET')
      ? '1xbet'
      : normalized.includes('MELBET')
        ? 'melbet'
        : '';
    if (!brand || !normalized.includes('LTAR1')) return null;
    return { brand, promo_code: 'LTAR1' };
  }
})();
