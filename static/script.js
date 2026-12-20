let activeDataset = null;
let activeChart = null;
let selectedFile = null;
const $ = (id) => document.getElementById(id);

function showMessage(message, success = false) {
  $('message').textContent = message;
  $('message').className = success ? 'message success' : 'message';
}
function pretty(value) { return value === null || value === undefined ? '—' : Number(value).toLocaleString(); }
function selectFile(file) {
  if (!file) return;
  selectedFile = file;
  $('fileName').textContent = `${file.name} · ${(file.size / 1024).toFixed(1)} KB`;
  $('uploadButton').disabled = false;
  showMessage('');
}
$('fileUpload').addEventListener('change', (event) => selectFile(event.target.files[0]));
['dragenter', 'dragover'].forEach(type => $('dropzone').addEventListener(type, event => { event.preventDefault(); $('dropzone').classList.add('dragover'); }));
['dragleave', 'drop'].forEach(type => $('dropzone').addEventListener(type, event => { event.preventDefault(); $('dropzone').classList.remove('dragover'); }));
$('dropzone').addEventListener('drop', event => selectFile(event.dataTransfer.files[0]));

$('uploadButton').addEventListener('click', async () => {
  if (!selectedFile) return;
  const button = $('uploadButton'); button.disabled = true; button.textContent = 'Uploading…';
  const form = new FormData(); form.append('file', selectedFile);
  try {
    const response = await fetch('/api/upload', { method: 'POST', body: form });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || 'Upload failed.');
    activeDataset = data.dataset_id;
    $('datasetTitle').textContent = data.filename;
    $('rowCount').textContent = pretty(data.rows); $('columnCount').textContent = pretty(data.columns); $('missingCount').textContent = pretty(data.missing_values);
    const select = $('columnSelect'); select.replaceChildren();
    data.column_names.forEach(name => { const option = document.createElement('option'); option.value = name; option.textContent = name; select.append(option); });
    renderPreview(data.preview, data.column_names);
    $('workspace').classList.remove('hidden');
    await loadSummary();
    await generateChart();
    showMessage('Dataset uploaded successfully.', true);
    $('workspace').scrollIntoView({ behavior: 'smooth', block: 'start' });
  } catch (error) { showMessage(error.message); }
  finally { button.disabled = false; button.innerHTML = 'Upload dataset <span>→</span>'; }
});

function renderPreview(rows, columns) {
  const table = $('previewTable'); table.replaceChildren();
  const head = document.createElement('thead'); const headRow = document.createElement('tr');
  columns.forEach(col => { const th = document.createElement('th'); th.textContent = col; headRow.append(th); }); head.append(headRow); table.append(head);
  const body = document.createElement('tbody');
  rows.forEach(row => { const tr = document.createElement('tr'); columns.forEach(col => { const td = document.createElement('td'); td.textContent = row[col] ?? '—'; tr.append(td); }); body.append(tr); }); table.append(body);
}
async function loadSummary() {
  const response = await fetch(`/api/datasets/${activeDataset}/summary`); const data = await response.json();
  if (!response.ok) throw new Error(data.detail || 'Could not load summary.');
  $('duplicateCount').textContent = pretty(data.duplicate_rows);
  const items = [ ['Numeric fields', data.numeric_columns.length], ['Categorical / other', data.categorical_columns.length], ['Missing cells', data.missing_values], ['Duplicate records', data.duplicate_rows] ];
  const profile = $('profileList'); profile.replaceChildren();
  items.forEach(([label, value]) => { const row = document.createElement('div'); row.className = 'profile-row'; const left = document.createElement('span'); left.textContent = label; const right = document.createElement('strong'); right.textContent = pretty(value); row.append(left, right); profile.append(row); });
}
$('generateButton').addEventListener('click', generateChart);
async function generateChart() {
  if (!activeDataset) return;
  const column = $('columnSelect').value; const type = $('chartType').value;
  try {
    const params = new URLSearchParams({ column, chart_type: type });
    const response = await fetch(`/api/datasets/${activeDataset}/chart?${params}`); const data = await response.json();
    if (!response.ok) throw new Error(data.detail || 'Could not create chart.');
    if (activeChart) activeChart.destroy();
    $('chartEmpty').style.display = 'none';
    const isPie = type === 'pie';
    activeChart = new Chart($('chartCanvas'), {
      type: isPie ? 'doughnut' : type === 'histogram' ? 'bar' : type,
      data: { labels: data.labels, datasets: [{ label: column, data: data.values, backgroundColor: isPie ? ['#a6ce72','#29483a','#d7e9b8','#6c9877','#e4bd76','#8aa8a0','#b4c6d0','#c5a2a2'] : '#9fc76a', borderColor: '#557c43', borderWidth: 1, borderRadius: isPie ? 0 : 5, tension: .3, fill: false }] },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: isPie, position: 'bottom', labels: { boxWidth: 9, usePointStyle: true, font: { family: 'DM Sans', size: 10 } } } }, scales: isPie ? {} : { x: { grid: { display: false }, ticks: { color: '#89958e', font: { size: 10 } } }, y: { beginAtZero: true, grid: { color: '#edf0ed' }, ticks: { color: '#89958e', font: { size: 10 } } } } }
    });
    $('chartCaption').textContent = `${type.charAt(0).toUpperCase() + type.slice(1)} chart · ${column} · ${pretty(data.total)} non-empty values`;
  } catch (error) { showMessage(error.message); }
}
$('resetButton').addEventListener('click', async () => {
  if (activeDataset) await fetch(`/api/datasets/${activeDataset}`, { method: 'DELETE' });
  activeDataset = null; selectedFile = null; if (activeChart) activeChart.destroy(); activeChart = null;
  $('workspace').classList.add('hidden'); $('fileUpload').value = ''; $('fileName').textContent = 'No file selected'; $('uploadButton').disabled = true; showMessage('Dataset removed.', true);
  $('chartEmpty').style.display = 'grid'; $('chartCaption').textContent = 'Upload a dataset to begin exploring.';
});
