function setupTabs() {
  const tabButtons = document.querySelectorAll('.tab-btn');
  const contents = document.querySelectorAll('.tab-content');

  tabButtons.forEach((button) => {
    button.addEventListener('click', () => {
      tabButtons.forEach((b) => b.classList.remove('active'));
      contents.forEach((content) => content.classList.remove('active'));
      button.classList.add('active');
      const target = document.getElementById(button.dataset.tab);
      if (target) {
        target.classList.add('active');
      }
    });
  });
}

// HTML escape function to prevent XSS
function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}

async function analyzeSecurity() {
  const analyzeBtn = document.getElementById('analyzeBtn');
  const sourceUrl = document.getElementById('sourceUrl');
  const insightContent = document.getElementById('insightContent');

  if (!analyzeBtn || !sourceUrl || !insightContent) {
    return;
  }

  analyzeBtn.addEventListener('click', async () => {
    const url = sourceUrl.value.trim();
    if (!url) {
      insightContent.innerHTML = '<p class="flash error">Enter a URL before analysis.</p>';
      return;
    }

    analyzeBtn.disabled = true;
    analyzeBtn.textContent = 'Analyzing...';

    try {
      const response = await fetch('/analyze', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ url }),
      });

      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.error || 'Analysis failed.');
      }

      const indicators = Array.isArray(data.indicators) ? data.indicators : [];
      const warningBadge = data.source === 'fallback'
        ? '<span class="badge fallback">Fallback Analysis Used</span>'
        : '';

      const listHtml = indicators.length
        ? `<ul>${indicators.map((item) => `<li>${escapeHtml(String(item))}</li>`).join('')}</ul>`
        : '<p>No indicators provided.</p>';

      insightContent.innerHTML = `
        ${warningBadge}
        <p><strong>Risk:</strong> ${escapeHtml(data.risk)}</p>
        <p><strong>Recommended Level:</strong> ${escapeHtml(String(data.recommended_level))}</p>
        <p><strong>Summary:</strong> ${escapeHtml(data.summary)}</p>
        <h4>Indicators</h4>
        ${listHtml}
        ${data.warning ? `<p class="muted">${escapeHtml(data.warning)}</p>` : ''}
      `;
    } catch (error) {
      insightContent.innerHTML = `<p class="flash error">${error.message}</p>`;
    } finally {
      analyzeBtn.disabled = false;
      analyzeBtn.textContent = 'Analyze Security';
    }
  });
}

function setupCopyButtons() {
  document.querySelectorAll('.copy-btn').forEach((button) => {
    button.addEventListener('click', async () => {
      const target = document.getElementById(button.dataset.copy);
      if (!target) {
        return;
      }

      const text = target.value !== undefined ? target.value : target.textContent;
      try {
        await navigator.clipboard.writeText(text.trim());
        const originalText = button.textContent;
        button.textContent = 'Copied';
        setTimeout(() => {
          button.textContent = originalText;
        }, 1200);
      } catch (_) {
        button.textContent = 'Copy failed';
      }
    });
  });
}

async function setupObfuscateForm() {
  const form = document.getElementById('obfuscateForm');
  if (!form) return;

  form.addEventListener('submit', async (e) => {
    e.preventDefault();

    const url = document.getElementById('sourceUrl').value.trim();
    const level = form.querySelector('select[name="level"]').value;
    const secretKey = form.querySelector('input[name="secret_key"]').value.trim();

    if (!url) {
      alert('Please enter a URL');
      return;
    }

    const btn = form.querySelector('button[type="submit"]');
    btn.disabled = true;
    btn.textContent = 'Obfuscating...';

    try {
      const response = await fetch('/obfuscate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          url,
          level: parseInt(level),
          secret_key: secretKey || undefined,
        }),
      });

      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.error || 'Obfuscation failed');
      }

      // Display result
      const resultDiv = form.parentElement.querySelector('.result-box:first-of-type') || 
                        document.createElement('div');
      resultDiv.className = 'result-box';
      resultDiv.innerHTML = `
        <h3>Obfuscated URL</h3>
        <textarea id="obfuscatedResult" readonly>${escapeHtml(data.obfuscated)}</textarea>
        <button type="button" class="btn mini copy-btn" data-copy="obfuscatedResult">Copy</button>
      `;
      
      if (!form.parentElement.querySelector('.result-box:first-of-type')) {
        form.parentElement.appendChild(resultDiv);
      } else {
        form.parentElement.querySelector('.result-box:first-of-type').replaceWith(resultDiv);
      }

      if (data.generated_key) {
        const keyDiv = document.createElement('div');
        keyDiv.className = 'result-box warning-box';
        keyDiv.innerHTML = `
          <h3>Generated Level 3 Key (Save this now)</h3>
          <textarea id="generatedKey" readonly>${escapeHtml(data.generated_key)}</textarea>
          <button type="button" class="btn mini copy-btn" data-copy="generatedKey">Copy Key</button>
        `;
        const existing = form.parentElement.querySelector('.warning-box');
        if (existing) existing.replaceWith(keyDiv);
        else form.parentElement.appendChild(keyDiv);
      }

      setupCopyButtons();
    } catch (error) {
      alert('Error: ' + error.message);
    } finally {
      btn.disabled = false;
      btn.textContent = 'Obfuscate URL';
    }
  });
}

async function setupDeobfuscateForm() {
  const form = document.getElementById('deobfuscateForm');
  if (!form) return;

  form.addEventListener('submit', async (e) => {
    e.preventDefault();

    const obfuscated = form.querySelector('textarea[name="obfuscated_text"]').value.trim();
    const level = form.querySelector('select[name="level"]').value;
    const secretKey = form.querySelector('input[name="secret_key"]').value.trim();

    if (!obfuscated) {
      alert('Please enter obfuscated text');
      return;
    }

    const btn = form.querySelector('button[type="submit"]');
    btn.disabled = true;
    btn.textContent = 'De-obfuscating...';

    try {
      const response = await fetch('/deobfuscate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          obfuscated,
          level: parseInt(level),
          secret_key: secretKey || undefined,
        }),
      });

      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.error || 'De-obfuscation failed');
      }

      // Display result
      const resultDiv = form.parentElement.querySelector('.result-box') || 
                        document.createElement('div');
      resultDiv.className = 'result-box';
      resultDiv.innerHTML = `
        <h3>Recovered URL</h3>
        <textarea id="deobfuscatedResult" readonly>${escapeHtml(data.deobfuscated)}</textarea>
        <button type="button" class="btn mini copy-btn" data-copy="deobfuscatedResult">Copy</button>
      `;
      
      if (!form.parentElement.querySelector('.result-box')) {
        form.parentElement.appendChild(resultDiv);
      } else {
        form.parentElement.querySelector('.result-box').replaceWith(resultDiv);
      }

      setupCopyButtons();
    } catch (error) {
      alert('Error: ' + error.message);
    } finally {
      btn.disabled = false;
      btn.textContent = 'De-obfuscate URL';
    }
  });
}

function setupDashboardDelete() {
  document.querySelectorAll('.delete-btn').forEach((button) => {
    button.addEventListener('click', async () => {
      const entryId = button.dataset.entryId;
      if (!entryId || !confirm('Are you sure you want to delete this entry?')) {
        return;
      }

      button.disabled = true;
      button.textContent = 'Deleting...';

      try {
        const response = await fetch(`/delete_entry/${entryId}`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' }
        });

        const data = await response.json();
        if (!response.ok) {
          throw new Error(data.error || 'Delete failed');
        }

        // Remove the table row
        const row = button.closest('tr');
        if (row) {
          row.style.opacity = '0';
          setTimeout(() => row.remove(), 300);
        }
      } catch (error) {
        alert('Error: ' + error.message);
        button.disabled = false;
        button.textContent = 'Delete';
      }
    });
  });
}

setupTabs();
setupObfuscateForm();
setupDeobfuscateForm();
analyzeSecurity();
setupCopyButtons();
setupDashboardDelete();
