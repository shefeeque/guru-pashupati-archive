// Simple, dependency-free client-side archive viewer
// Loads ../data/videos_enriched.json (adjust path when deploying)

let allVideos = [];
let filteredVideos = [];
let currentView = 'grid';

let activeCategories = new Set();
let activePlaylists = new Set();
let activeLanguage = null;

const CATEGORY_COLORS = {
  "Karma & Mahapaap": "#ef4444",
  "Health, Longevity & Immortality": "#f59e0b",
  "Mind Mastery & Daily Life": "#8b5cf6",
  "Practical Techniques": "#10b981",
  "Challenges & Structured Practices": "#06b6d4",
  "Relationships, Masculinity & Society": "#78716c",
  "Bhairav Baba & Lineage": "#3b82f6",
  "Dharma Upadesh & Philosophy": "#f97316",
  "Q&A, Live Sessions": "#64748b",
  "Scriptures & Teachings": "#6366f1",
  "Daily Practices & Healing": "#14b8a6",
  "General / Other": "#52525b"
};

async function loadData() {
  try {
    const res = await fetch('../data/videos_enriched.json');
    const data = await res.json();
    allVideos = data.videos || data; // support both formats
    
    // Normalize data
    allVideos = allVideos.map(v => ({
      ...v,
      url: cleanUrl(v),
      durationDisplay: getDurationDisplay(v)
    }));
    
    initFilters();
    applyFilters();
    updateStats();
  } catch (e) {
    console.error(e);
    document.getElementById('resources-container').innerHTML = `
      <div class="col-span-full p-8 text-center text-red-400">
        Failed to load data. Make sure you're running from the project root and data/videos_enriched.json exists.
      </div>`;
  }
}

function cleanUrl(v) {
  let u = v.url || '';
  if (u.includes('|')) u = u.split('|').pop();
  if (!u.startsWith('http')) u = `https://www.youtube.com/watch?v=${v.id}`;
  return u;
}

function getDurationDisplay(v) {
  if (v.duration_seconds) {
    const mins = Math.floor(v.duration_seconds / 60);
    return `${mins} min`;
  }
  return v.duration || '';
}

function initFilters() {
  // Categories
  const allCats = new Set();
  allVideos.forEach(v => (v.categories || []).forEach(c => allCats.add(c)));
  
  const catContainer = document.getElementById('category-filters');
  catContainer.innerHTML = '';
  
  Array.from(allCats).sort().forEach(cat => {
    const color = CATEGORY_COLORS[cat] || '#52525b';
    const el = document.createElement('button');
    el.className = `filter-chip px-3 py-1 text-xs rounded-full border border-zinc-700 flex items-center gap-1.5`;
    el.innerHTML = `
      <span class="inline-block w-2 h-2 rounded-full" style="background:${color}"></span>
      <span>${cat}</span>
    `;
    el.onclick = () => toggleCategory(cat, el);
    catContainer.appendChild(el);
  });

  // Playlists
  const allPlaylists = new Set();
  allVideos.forEach(v => (v.playlists || []).forEach(p => allPlaylists.add(p)));
  
  const plContainer = document.getElementById('playlist-filters');
  plContainer.innerHTML = '';
  
  Array.from(allPlaylists).sort().forEach(pl => {
    const el = document.createElement('button');
    el.className = `filter-chip px-3 py-1 text-xs rounded-full border border-zinc-700`;
    el.textContent = pl;
    el.onclick = () => togglePlaylist(pl, el);
    plContainer.appendChild(el);
  });

  // Search listener
  const searchInput = document.getElementById('search');
  searchInput.addEventListener('input', () => applyFilters());
}

function toggleCategory(cat, el) {
  if (activeCategories.has(cat)) {
    activeCategories.delete(cat);
    el.classList.remove('active', 'border-zinc-800');
  } else {
    activeCategories.add(cat);
    el.classList.add('active', 'border-zinc-800');
  }
  applyFilters();
}

function togglePlaylist(pl, el) {
  if (activePlaylists.has(pl)) {
    activePlaylists.delete(pl);
    el.classList.remove('active', 'border-zinc-800');
  } else {
    activePlaylists.add(pl);
    el.classList.add('active', 'border-zinc-800');
  }
  applyFilters();
}

function filterByLanguage(lang) {
  activeLanguage = (activeLanguage === lang) ? null : lang;
  applyFilters();
}

function clearFilters() {
  activeCategories.clear();
  activePlaylists.clear();
  activeLanguage = null;
  
  // reset UI
  document.querySelectorAll('#category-filters .filter-chip, #playlist-filters .filter-chip')
    .forEach(el => el.classList.remove('active', 'border-zinc-800'));
  
  document.getElementById('search').value = '';
  applyFilters();
}

function applyFilters() {
  const searchTerm = (document.getElementById('search').value || '').toLowerCase().trim();

  filteredVideos = allVideos.filter(v => {
    // Search
    if (searchTerm) {
      const haystack = [
        v.title || '',
        ...(v.categories || []),
        ...(v.playlists || []),
        v.description || ''
      ].join(' ').toLowerCase();
      if (!haystack.includes(searchTerm)) return false;
    }

    // Language
    if (activeLanguage && v.language !== activeLanguage) return false;

    // Categories (AND logic if multiple selected)
    if (activeCategories.size > 0) {
      const hasAll = Array.from(activeCategories).every(cat => 
        (v.categories || []).includes(cat)
      );
      if (!hasAll) return false;
    }

    // Playlists
    if (activePlaylists.size > 0) {
      const hasPlaylist = (v.playlists || []).some(p => activePlaylists.has(p));
      if (!hasPlaylist) return false;
    }

    return true;
  });

  renderResources();
  updateResultsCount();
}

function renderResources() {
  const container = document.getElementById('resources-container');
  const empty = document.getElementById('empty-state');
  container.innerHTML = '';

  if (filteredVideos.length === 0) {
    empty.classList.remove('hidden');
    return;
  } else {
    empty.classList.add('hidden');
  }

  if (currentView === 'grid') {
    container.className = 'grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4';
    
    filteredVideos.forEach(video => {
      const card = document.createElement('div');
      card.className = 'resource-card bg-zinc-900 border border-zinc-800 rounded-2xl p-4 flex flex-col';
      
      const cats = (video.categories || []).slice(0, 2).map(cat => {
        const color = CATEGORY_COLORS[cat] || '#52525b';
        return `<span class="inline-block text-[10px] px-1.5 py-0.5 rounded" style="background:${color}20;color:${color}">${cat}</span>`;
      }).join('');

      card.innerHTML = `
        <div class="flex-1">
          <div class="flex justify-between items-start gap-2">
            <h3 class="font-medium text-sm leading-tight line-clamp-3">${video.title || 'Untitled'}</h3>
          </div>
          
          <div class="mt-3 flex flex-wrap gap-1">
            ${cats}
          </div>
          
          <div class="mt-3 text-xs text-zinc-400 space-y-1">
            <div class="flex items-center gap-2">
              <i class="fa-solid fa-clock w-3"></i>
              <span>${video.durationDisplay || '—'}</span>
            </div>
            <div class="flex items-center gap-2">
              <i class="fa-solid fa-language w-3"></i>
              <span>${video.language || '—'}</span>
            </div>
          </div>
        </div>
        
        <div class="mt-4 pt-3 border-t border-zinc-800 flex items-center justify-between">
          <a href="${video.url}" target="_blank" 
             class="inline-flex items-center gap-x-1.5 text-xs bg-zinc-800 hover:bg-zinc-700 px-3 py-1.5 rounded-xl text-white">
            <i class="fa-brands fa-youtube"></i>
            <span class="font-medium">Watch</span>
          </a>
          <span class="text-[10px] text-zinc-500 font-mono">${video.id}</span>
        </div>
      `;
      container.appendChild(card);
    });
  } else {
    // Table view
    container.className = 'overflow-x-auto';
    const table = document.createElement('table');
    table.className = 'w-full text-sm border-collapse';
    table.innerHTML = `
      <thead>
        <tr class="text-left text-xs text-zinc-400 border-b border-zinc-800">
          <th class="py-2 pr-4 font-normal">Title</th>
          <th class="py-2 pr-4 font-normal">Language</th>
          <th class="py-2 pr-4 font-normal">Duration</th>
          <th class="py-2 pr-4 font-normal">Categories</th>
          <th class="py-2 font-normal"></th>
        </tr>
      </thead>
      <tbody></tbody>
    `;
    
    const tbody = table.querySelector('tbody');
    
    filteredVideos.forEach(v => {
      const tr = document.createElement('tr');
      tr.className = 'border-b border-zinc-800 hover:bg-zinc-900';
      const cats = (v.categories || []).join(', ');
      tr.innerHTML = `
        <td class="py-3 pr-4">
          <a href="${v.url}" target="_blank" class="hover:underline">${v.title}</a>
        </td>
        <td class="py-3 pr-4 text-xs text-zinc-400">${v.language || ''}</td>
        <td class="py-3 pr-4 text-xs text-zinc-400">${v.durationDisplay || ''}</td>
        <td class="py-3 pr-4 text-xs text-zinc-400 max-w-[280px]">${cats}</td>
        <td class="py-3">
          <a href="${v.url}" target="_blank" class="text-xs px-2 py-1 bg-zinc-800 rounded">Open</a>
        </td>
      `;
      tbody.appendChild(tr);
    });
    
    container.appendChild(table);
  }
}

function updateResultsCount() {
  const el = document.getElementById('results-count');
  el.textContent = `${filteredVideos.length} / ${allVideos.length} resources`;
}

function updateStats() {
  const el = document.getElementById('stats');
  const uniqueCats = new Set();
  allVideos.forEach(v => (v.categories || []).forEach(c => uniqueCats.add(c)));
  
  el.innerHTML = `
    ${allVideos.length} videos • ${uniqueCats.size} categories
  `;
}

function toggleView(mode) {
  currentView = mode;
  document.getElementById('view-grid-btn').classList.toggle('text-white', mode === 'grid');
  document.getElementById('view-table-btn').classList.toggle('text-white', mode === 'table');
  renderResources();
}

function filterByLanguage(lang) {
  // Toggle
  activeLanguage = activeLanguage === lang ? null : lang;
  applyFilters();
}

// Boot
document.addEventListener('DOMContentLoaded', () => {
  loadData();
  
  // Keyboard shortcut
  document.addEventListener('keydown', (e) => {
    if (e.key === '/' && document.activeElement.tagName === 'BODY') {
      e.preventDefault();
      document.getElementById('search').focus();
    }
  });
});
