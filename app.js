const files = [];
const fileInput = document.querySelector('#file-input');
const dropzone = document.querySelector('#dropzone');
const browseButton = document.querySelector('#browse-button');
const fileList = document.querySelector('#file-list');
const queueSummary = document.querySelector('#queue-summary');
const transcribeButton = document.querySelector('#transcribe-button');
const dialog = document.querySelector('#settings-dialog');
const settingsForm = document.querySelector('#settings-form');
const languageInput = document.querySelector('#language');
const modelInput = document.querySelector('#model-path');
const formatInput = document.querySelector('#output-format');
const convertInput = document.querySelector('#convert-audio');
const commandPreview = document.querySelector('#command-preview');
const toast = document.querySelector('#toast');

const languageLabels = { de: 'Deutsch', en: 'English', fr: 'Français', es: 'Español', it: 'Italiano', nl: 'Nederlands', pt: 'Português', ja: '日本語', zh: '中文', auto: 'Automatisch' };

function formatSize(bytes) {
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function addFiles(selectedFiles) {
  [...selectedFiles].filter((file) => !files.some((existing) => existing.name === file.name && existing.size === file.size)).forEach((file) => files.push(file));
  renderFiles();
}

function renderFiles() {
  fileList.innerHTML = files.map((file, index) => `
    <div class="file-row" style="animation-delay: ${index * 50}ms">
      <span class="file-type">${file.name.split('.').pop().toUpperCase()}</span>
      <span class="file-name" title="${file.name}">${file.name}</span>
      <span class="file-size">${formatSize(file.size)}</span>
      <button class="remove-file" type="button" data-index="${index}" aria-label="${file.name} entfernen">×</button>
    </div>`).join('');
  const count = files.length;
  queueSummary.textContent = count ? `${count} ${count === 1 ? 'Datei' : 'Dateien'} bereit` : 'Noch keine Dateien ausgewählt';
  transcribeButton.disabled = count === 0;
}

function updateCommand() {
  const language = languageInput.value;
  const format = formatInput.value;
  const model = modelInput.value || '~/whisper-models/ggml-large-v3-turbo.bin';
  const firstFile = files[0]?.name || 'aufnahme.opus';
  const source = `"/Pfad/zur/${firstFile}"`;
  const wavPath = `/tmp/${firstFile.replace(/\.[^.]+$/, '')}.wav`;
  const preparation = convertInput.checked ? `ffmpeg -i ${source} -ar 16000 -ac 1 "${wavPath}" && ` : '';
  const input = convertInput.checked ? `"${wavPath}"` : source;
  commandPreview.textContent = `${preparation}whisper-cli -m ${model} -f ${input} -l ${language} -o${format}`;
}

function showToast(message) {
  toast.textContent = message;
  toast.classList.add('show');
  window.clearTimeout(showToast.timeout);
  showToast.timeout = window.setTimeout(() => toast.classList.remove('show'), 3200);
}

browseButton.addEventListener('click', () => fileInput.click());
dropzone.addEventListener('click', (event) => { if (event.target !== browseButton) fileInput.click(); });
dropzone.addEventListener('keydown', (event) => { if (event.key === 'Enter' || event.key === ' ') fileInput.click(); });
fileInput.addEventListener('change', (event) => addFiles(event.target.files));
['dragenter', 'dragover'].forEach((eventName) => dropzone.addEventListener(eventName, (event) => { event.preventDefault(); dropzone.classList.add('is-over'); }));
['dragleave', 'drop'].forEach((eventName) => dropzone.addEventListener(eventName, (event) => { event.preventDefault(); dropzone.classList.remove('is-over'); }));
dropzone.addEventListener('drop', (event) => addFiles(event.dataTransfer.files));
fileList.addEventListener('click', (event) => { const button = event.target.closest('.remove-file'); if (!button) return; files.splice(Number(button.dataset.index), 1); renderFiles(); updateCommand(); });
transcribeButton.addEventListener('click', () => { updateCommand(); dialog.showModal(); });
[languageInput, modelInput, formatInput, convertInput].forEach((input) => input.addEventListener('input', updateCommand));
settingsForm.addEventListener('submit', (event) => {
  if (event.submitter?.value !== 'default') return;
  event.preventDefault();
  const label = languageLabels[languageInput.value];
  dialog.close();
  showToast(`${files.length} ${files.length === 1 ? 'Befehl' : 'Befehle'} für ${label} vorbereitet. In der Desktop-App würden sie jetzt ausgeführt.`);
  document.querySelectorAll('.file-row').forEach((row) => { const status = document.createElement('span'); status.className = 'file-status ready'; status.textContent = 'bereit'; row.replaceChildren(row.children[0], row.children[1], status, row.children[3]); });
});

renderFiles();
updateCommand();
