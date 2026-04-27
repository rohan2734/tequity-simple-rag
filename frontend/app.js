/* global state */
let config = {};
let ingestedDocs = [];

const API = '';  // same origin

const LLM_MODELS = {
  anthropic: [
    { value: 'claude-haiku-4-5-20251001', label: 'Claude Haiku 4.5' },
    { value: 'claude-sonnet-4-6',         label: 'Claude Sonnet 4.6' },
    { value: 'claude-opus-4-7',           label: 'Claude Opus 4.7' },
  ],
  openai: [
    { value: 'gpt-4o-mini',   label: 'GPT-4o mini' },
    { value: 'gpt-4o',        label: 'GPT-4o' },
    { value: 'gpt-4-turbo',   label: 'GPT-4 Turbo' },
    { value: 'gpt-3.5-turbo', label: 'GPT-3.5 Turbo' },
  ],
};

function updateLlmModels(selectedModel) {
  const provider = document.getElementById('cfg_llm_provider').value;
  const modelSelect = document.getElementById('cfg_llm_model');
  const models = LLM_MODELS[provider] || [];
  modelSelect.innerHTML = models
    .map(m => `<option value="${m.value}">${m.label}</option>`)
    .join('');
  if (selectedModel) {
    modelSelect.value = selectedModel;
  }
}

// ── Toast ─────────────────────────────────────────────────────────────────

function toast(msg, type = 'ok') {
  const el = document.createElement('div');
  el.className = `toast ${type}`;
  el.textContent = msg;
  document.getElementById('toast-container').appendChild(el);
  setTimeout(() => el.remove(), 3500);
}

// ── Config ────────────────────────────────────────────────────────────────

async function loadConfig() {
  try {
    const res = await fetch(`${API}/config`);
    config = await res.json();
    renderConfig(config);
  } catch (e) {
    toast('Failed to load config', 'err');
  }
}

async function saveConfig() {
  const payload = collectConfig();
  try {
    const res = await fetch(`${API}/config`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      const err = await res.json();
      toast(`Config error: ${err.error}`, 'err');
      return;
    }
    config = await res.json();
    toast('Config saved', 'ok');
  } catch (e) {
    toast('Failed to save config', 'err');
  }
}

function renderConfig(cfg) {
  const set = (id, val) => {
    const el = document.getElementById(id);
    if (!el) return;
    if (el.type === 'checkbox') el.checked = val;
    else el.value = val;
    // update slider display
    const disp = document.getElementById(id + '_val');
    if (disp) disp.textContent = val;
  };

  set('cfg_embedding_provider', cfg.embedding_provider);
  set('cfg_embedding_model', cfg.embedding_model);
  set('cfg_embedding_batch_size', cfg.embedding_batch_size);
  set('cfg_chunk_size', cfg.chunk_size);
  set('cfg_chunk_overlap', cfg.chunk_overlap);
  set('cfg_retrieval_top_k', cfg.retrieval_top_k);
  set('cfg_semantic_weight', cfg.semantic_weight);
  set('cfg_keyword_weight', cfg.keyword_weight);
  set('cfg_rrf_k_constant', cfg.rrf_k_constant);
  set('cfg_reranker_enabled', cfg.reranker_enabled);
  set('cfg_reranker_model', cfg.reranker_model);
  set('cfg_reranker_top_n', cfg.reranker_top_n);
  set('cfg_llm_provider', cfg.llm_provider);
  updateLlmModels(cfg.llm_model);
  set('cfg_llm_max_tokens', cfg.llm_max_tokens);
  set('cfg_llm_timeout_sec', cfg.llm_timeout_sec);
  set('cfg_llm_retries', cfg.llm_retries);
  set('cfg_llm_system_prompt', cfg.llm_system_prompt);
  set('cfg_llm_user_prompt_template', cfg.llm_user_prompt_template);
}

function collectConfig() {
  const num = id => Number(document.getElementById(id).value);
  const str = id => document.getElementById(id).value;
  const bool = id => document.getElementById(id).checked;
  const flt = id => parseFloat(document.getElementById(id).value);

  return {
    embedding_provider: str('cfg_embedding_provider'),
    embedding_model: str('cfg_embedding_model'),
    embedding_batch_size: num('cfg_embedding_batch_size'),
    chunk_size: num('cfg_chunk_size'),
    chunk_overlap: num('cfg_chunk_overlap'),
    retrieval_top_k: num('cfg_retrieval_top_k'),
    semantic_weight: flt('cfg_semantic_weight'),
    keyword_weight: flt('cfg_keyword_weight'),
    rrf_k_constant: num('cfg_rrf_k_constant'),
    reranker_enabled: bool('cfg_reranker_enabled'),
    reranker_model: str('cfg_reranker_model'),
    reranker_top_n: num('cfg_reranker_top_n'),
    llm_provider: str('cfg_llm_provider'),
    llm_model: str('cfg_llm_model'),
    llm_max_tokens: num('cfg_llm_max_tokens'),
    llm_timeout_sec: flt('cfg_llm_timeout_sec'),
    llm_retries: num('cfg_llm_retries'),
    llm_system_prompt: str('cfg_llm_system_prompt'),
    llm_user_prompt_template: str('cfg_llm_user_prompt_template'),
  };
}

// ── Ingest ────────────────────────────────────────────────────────────────

async function ingestDocs() {
  const id = document.getElementById('doc_id').value.trim();
  const content = document.getElementById('doc_content').value.trim();
  if (!id || !content) { toast('Fill in both ID and content', 'err'); return; }

  const btn = document.getElementById('ingest_btn');
  btn.disabled = true;
  btn.innerHTML = '<span class="spinner"></span> Ingesting…';

  try {
    const res = await fetch(`${API}/ingest`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ documents: [{ id, content }] }),
    });
    const body = await res.json();
    if (!res.ok) { toast(`Ingest error: ${body.error}`, 'err'); return; }
    ingestedDocs.push(id);
    renderDocList();
    document.getElementById('doc_id').value = '';
    document.getElementById('doc_content').value = '';
    toast(`"${id}" queued for ingestion`, 'ok');
  } catch (e) {
    toast('Network error during ingest', 'err');
  } finally {
    btn.disabled = false;
    btn.textContent = 'Ingest Document';
  }
}

async function ingestBatch() {
  const raw = document.getElementById('batch_json').value.trim();
  let docs;
  try {
    docs = JSON.parse(raw);
    if (!Array.isArray(docs)) throw new Error('Expected array');
  } catch (e) {
    toast('Invalid JSON array', 'err');
    return;
  }

  const btn = document.getElementById('batch_btn');
  btn.disabled = true;
  btn.innerHTML = '<span class="spinner"></span> Ingesting…';

  try {
    const res = await fetch(`${API}/ingest`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ documents: docs }),
    });
    const body = await res.json();
    if (!res.ok) { toast(`Batch error: ${body.error}`, 'err'); return; }
    docs.forEach(d => ingestedDocs.push(d.id));
    renderDocList();
    toast(`${body.doc_count} documents queued`, 'ok');
  } catch (e) {
    toast('Network error during batch ingest', 'err');
  } finally {
    btn.disabled = false;
    btn.textContent = 'Ingest Batch';
  }
}

function renderDocList() {
  const list = document.getElementById('doc_list');
  list.innerHTML = ingestedDocs.map(id =>
    `<div class="doc-item"><span>${id}</span><span class="badge badge-ok">ingested</span></div>`
  ).join('');
  document.getElementById('doc_count').textContent = `${ingestedDocs.length} document(s)`;
}

// ── Query ─────────────────────────────────────────────────────────────────

async function runQuery() {
  const question = document.getElementById('question_input').value.trim();
  if (!question) { toast('Enter a question', 'err'); return; }

  const btn = document.getElementById('query_btn');
  btn.disabled = true;
  btn.innerHTML = '<span class="spinner"></span> Asking…';
  document.getElementById('answer_area').innerHTML = '';

  try {
    const res = await fetch(`${API}/query`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question }),
    });
    const body = await res.json();

    if (!res.ok) {
      renderError(body);
      toast(`Query error: ${body.error}`, 'err');
      return;
    }
    renderAnswer(body);
  } catch (e) {
    toast('Network error during query', 'err');
  } finally {
    btn.disabled = false;
    btn.textContent = 'Ask';
  }
}

function renderAnswer(body) {
  const area = document.getElementById('answer_area');

  const citationChips = (body.citations || []).map(c =>
    `<span class="citation-chip" title="Chunk: ${c}">${c}</span>`
  ).join('');

  const latencyRows = Object.entries(body.latency_ms || {}).map(([k, v]) =>
    `<tr><td>${k}</td><td>${v} ms</td></tr>`
  ).join('');

  const tokenInfo = body.token_usage
    ? `<span class="badge badge-info">in: ${body.token_usage.input} tok</span>
       <span class="badge badge-info">out: ${body.token_usage.output} tok</span>`
    : '';

  area.innerHTML = `
    <div class="answer-card">
      <div class="answer-text">${escHtml(body.answer)}</div>
      <div class="answer-meta">
        <span style="font-size:12px;color:var(--text-muted)">Citations:</span>
        ${citationChips || '<span style="color:var(--text-muted);font-size:12px">none</span>'}
        ${tokenInfo}
      </div>
      ${latencyRows ? `
        <table class="latency-table">
          <tbody>${latencyRows}</tbody>
        </table>` : ''}
    </div>`;
}

function renderError(body) {
  const area = document.getElementById('answer_area');
  area.innerHTML = `
    <div class="answer-card" style="border-color:var(--error)">
      <div style="color:var(--error);font-weight:600;margin-bottom:6px">Error</div>
      <div class="answer-text">${escHtml(body.error || 'Unknown error')}</div>
      ${body.retryable ? '<div style="margin-top:8px"><span class="badge badge-warn">retryable</span></div>' : ''}
    </div>`;
}

// ── Collapsible sections ──────────────────────────────────────────────────

function toggleSection(headerId) {
  const header = document.getElementById(headerId);
  const body = header.nextElementSibling;
  header.classList.toggle('open');
  body.classList.toggle('hidden');
}

// ── Slider live display ───────────────────────────────────────────────────

function syncSlider(id) {
  const el = document.getElementById(id);
  const disp = document.getElementById(id + '_val');
  if (disp) disp.textContent = el.value;
}

// ── Utils ─────────────────────────────────────────────────────────────────

function escHtml(str) {
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

// ── Init ──────────────────────────────────────────────────────────────────

window.addEventListener('DOMContentLoaded', () => {
  loadConfig();

  document.getElementById('question_input').addEventListener('keydown', e => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); runQuery(); }
  });
});
